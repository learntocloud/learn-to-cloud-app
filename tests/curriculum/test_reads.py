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
    get_curriculum_prompts,
    get_phase_by_slug,
)
from learn_to_cloud.schemas.curriculum import Lesson, Phase

pytestmark = pytest.mark.unit


def test_prompts_preserve_content_and_curriculum_order():
    phases = [
        Phase(
            uuid=uuid4(),
            name=f"Phase {order}",
            slug=f"phase{order}",
            order=order,
            lessons=[
                Lesson(title="External resource", url="https://example.com"),
                Lesson(
                    title="Practice",
                    slug="practice",
                    file="lessons/practice.md",
                    markdown=(
                        "```text\nNot an AI prompt\n```\n\n"
                        "```python\nprint('not a prompt')\n```\n\n"
                        "```prompt\nAsk about <input> & wait.\n\n"
                        "Keep this line.\n```\n\n"
                        "```prompt\nAsk a follow-up.\n```\n"
                    ),
                ),
            ],
        )
        for order in (1, 5)
    ]
    with patch(
        "learn_to_cloud.curriculum.reads.get_curriculum_catalog",
        return_value=SimpleNamespace(phases=phases),
    ):
        groups = get_curriculum_prompts()

    assert [group.phase_order for group in groups] == [1, 5]
    assert [group.lesson_url for group in groups] == [
        "/phase/1/practice",
        "/phase/5/practice",
    ]
    assert groups[0].lesson_title == "Practice"
    assert groups[0].prompts == (
        "Ask about <input> & wait.\n\nKeep this line.\n",
        "Ask a follow-up.\n",
    )


def test_prompt_collection_uses_the_packaged_lessons():
    groups = get_curriculum_prompts()
    assert [(group.phase_order, len(group.prompts)) for group in groups] == [
        (1, 4),
        (5, 2),
        (7, 1),
    ]
    for group in groups:
        phase = get_phase_by_slug(f"phase{group.phase_order}")
        assert phase is not None
        lesson = next(
            lesson
            for lesson in phase.lessons
            if group.lesson_url.endswith(f"/{lesson.slug}")
        )
        assert lesson.markdown is not None
        assert all(prompt in lesson.markdown for prompt in group.prompts)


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
