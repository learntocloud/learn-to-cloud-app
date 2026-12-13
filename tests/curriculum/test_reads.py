"""Unit tests for the catalog-backed curriculum read API.

These are pure in-memory lookups over the process-level
``CurriculumCatalog`` singleton (the real packaged artifact), so no DB
or mocking is needed -- every function here is synchronous.
"""

from __future__ import annotations

import pytest

from learn_to_cloud.curriculum.reads import find_lesson_index, get_phase_by_slug

pytestmark = pytest.mark.unit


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
