"""Next links between lessons on a phase."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from learn_to_cloud.schemas.curriculum import Phase


def build_next_link(
    phase: Phase, index: int, *, has_verification: bool
) -> dict[str, str]:
    """Return the link after a lesson: the next lesson, then verification."""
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
            "url": f"/verifications/phase/{phase.order}",
        }
    return {"name": phase.name, "url": f"/phase/{phase.order}"}
