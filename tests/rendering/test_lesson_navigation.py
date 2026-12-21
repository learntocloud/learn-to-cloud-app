"""Lesson next-link boundaries within a phase."""

import pytest

from learn_to_cloud.rendering.lesson_navigation import (
    build_next_link,
    build_prev_link,
)
from learn_to_cloud.schemas.curriculum import Lesson, Phase


def _phase() -> Phase:
    return Phase(
        order=1,
        slug="phase1",
        name="Linux and Bash",
        description="",
        uuid="00000000-0000-4000-8000-000000000001",
        lessons=[
            Lesson(title="Page A", file="a.md", slug="a", markdown="# A"),
            Lesson(title="Link B", url="https://example.com"),
            Lesson(title="Page C", file="c.md", slug="c", markdown="# C"),
        ],
    )


@pytest.mark.unit
class TestBuildNextLink:
    def test_inline_lesson_links_to_phase_anchor(self):
        assert build_next_link(
            _phase(), 0, has_verification=False, is_last_phase=False
        ) == {
            "name": "Link B",
            "url": "/phase/1#lesson-2",
        }

    def test_page_lesson_links_to_its_page(self):
        assert build_next_link(
            _phase(), 1, has_verification=False, is_last_phase=False
        ) == {
            "name": "Page C",
            "url": "/phase/1/c",
        }

    def test_last_lesson_goes_to_verification_when_available(self):
        assert build_next_link(
            _phase(), 2, has_verification=True, is_last_phase=False
        ) == {
            "name": "Phase 1 verification",
            "url": "/phase/1/verification",
        }

    def test_last_lesson_returns_to_phase_without_verification(self):
        assert build_next_link(
            _phase(), 2, has_verification=False, is_last_phase=False
        ) == {
            "name": "Linux and Bash",
            "url": "/phase/1",
        }

    def test_last_lesson_of_last_phase_goes_to_done(self):
        assert build_next_link(
            _phase(), 2, has_verification=False, is_last_phase=True
        ) == {"name": "You’re done", "url": "/done"}


@pytest.mark.unit
class TestBuildPrevLink:
    def test_first_lesson_has_no_previous(self):
        assert build_prev_link(_phase(), 0) is None

    def test_inline_lesson_links_to_phase_anchor(self):
        assert build_prev_link(_phase(), 2) == {
            "name": "Link B",
            "url": "/phase/1#lesson-2",
        }

    def test_page_lesson_links_to_its_page(self):
        assert build_prev_link(_phase(), 1) == {
            "name": "Page A",
            "url": "/phase/1/a",
        }
