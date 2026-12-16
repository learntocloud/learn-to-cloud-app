"""Unit tests for the catalog-backed curriculum read API.

These are pure in-memory lookups over the process-level
``CurriculumCatalog`` singleton (the real packaged artifact), so no DB
or mocking is needed -- every function here is synchronous.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest

from learn_to_cloud.curriculum.reads import (
    find_lesson_index,
    get_lesson_study_prompts,
    get_phase_by_slug,
)
from learn_to_cloud.schemas.curriculum import Lesson, Phase

pytestmark = pytest.mark.unit


def test_study_prompts_group_by_phase_with_absolute_lesson_urls():
    def phase(order: int, *lessons: Lesson) -> Phase:
        return Phase(
            uuid=uuid4(),
            name=f"Phase {order}",
            slug=f"phase{order}",
            order=order,
            lessons=list(lessons),
        )

    def page(slug: str, study_prompt: str | None) -> Lesson:
        return Lesson(
            title=slug.title(),
            slug=slug,
            file=f"lessons/{slug}.md",
            markdown="#",
            study_prompt=study_prompt,
        )

    phases = [
        phase(0, page("no-prompt", None)),
        phase(
            2,
            Lesson(title="External resource", url="https://example.com"),
            page("first", "Quiz me."),
            page("second", "Ask me."),
        ),
    ]
    with patch(
        "learn_to_cloud.curriculum.reads.get_curriculum_catalog",
        return_value=SimpleNamespace(phases=phases),
    ):
        (group,) = get_lesson_study_prompts("https://learntocloud.guide/")

    assert (group.phase_order, group.phase_name) == (2, "Phase 2")
    first, second = group.prompts
    assert first.text == "Quiz me.\n\nLesson: https://learntocloud.guide/phase/2/first"
    assert (first.lesson_title, first.lesson_url, first.anchor) == (
        "First",
        "/phase/2/first",
        "study-2-first",
    )
    assert second.anchor == "study-2-second"


class TestGetPhaseBySlug:
    def test_unknown_slug_returns_none(self):
        assert get_phase_by_slug("not-a-real-phase") is None


class TestFindLessonIndex:
    def test_finds_lesson_page_by_slug(self):
        phase = get_phase_by_slug("phase1")
        assert phase is not None
        index, slug = next(
            (i, lesson.slug)
            for i, lesson in enumerate(phase.lessons)
            if lesson.slug is not None
        )
        assert find_lesson_index(phase, slug) == index

    def test_unknown_slug_returns_none(self):
        phase = get_phase_by_slug("phase1")
        assert phase is not None
        assert find_lesson_index(phase, "not-a-real-lesson") is None
