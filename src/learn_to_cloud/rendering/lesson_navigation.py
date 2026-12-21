"""Next links between lessons on a phase."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from learn_to_cloud.schemas.curriculum import Phase


def build_prev_link(phase: Phase, index: int) -> dict[str, str] | None:
    """Return the link before a lesson, or None on the first lesson."""
    if index <= 0:
        return None
    lesson = phase.lessons[index - 1]
    if lesson.has_page:
        url = f"/phase/{phase.order}/{lesson.slug}"
    else:
        url = f"/phase/{phase.order}#lesson-{index}"
    return {"name": lesson.title, "url": url}


def build_next_link(
    phase: Phase, index: int, *, has_verification: bool, is_last_phase: bool
) -> dict[str, str]:
    """Return the link after a lesson: next lesson, verification, or the end."""
    if index + 1 < len(phase.lessons):
        lesson = phase.lessons[index + 1]
        if lesson.has_page:
            url = f"/phase/{phase.order}/{lesson.slug}"
        else:
            url = f"/phase/{phase.order}#lesson-{index + 2}"
        return {"name": lesson.title, "url": url}
    if has_verification:
        return {
            "name": f"Phase {phase.order} verification",
            "url": f"/phase/{phase.order}/verification",
        }
    if is_last_phase:
        return {"name": "You’re done", "url": "/done"}
    return {"name": phase.name, "url": f"/phase/{phase.order}"}
