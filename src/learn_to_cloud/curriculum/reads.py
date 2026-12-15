"""Public curriculum read API (catalog-backed).

Runtime reads in the API go through the packaged, process-level
:class:`~learn_to_cloud.curriculum.catalog.CurriculumCatalog`
instead of the database. The catalog is loaded once per process (at
startup, and lazily via ``get_curriculum_catalog``'s ``lru_cache``), so
every function here is a synchronous, in-memory lookup -- no
``AsyncSession``, no I/O.

For authoring and strict cross-file validation, use
``learn_to_cloud.curriculum.yaml_loader``.
"""

from __future__ import annotations

from dataclasses import dataclass

from learn_to_cloud.curriculum.catalog import get_curriculum_catalog
from learn_to_cloud.curriculum.prompts import PROMPT_FENCE, PROMPT_KINDS, PromptKind
from learn_to_cloud.schemas.curriculum import LessonOverview, Phase, PhaseOverview
from learn_to_cloud.schemas.requirements import HandsOnRequirement


@dataclass(frozen=True)
class CurriculumPrompt:
    """One copyable AI prompt and its source lesson."""

    text: str
    phase_order: int
    phase_name: str
    lesson_title: str
    lesson_url: str


@dataclass(frozen=True)
class PromptGroup:
    """Curriculum prompts of one kind."""

    kind: PromptKind
    prompts: tuple[CurriculumPrompt, ...]


def get_curriculum_prompts() -> tuple[PromptGroup, ...]:
    """Collect marked AI prompts by kind, in curriculum order within each kind."""
    by_kind: dict[str, list[CurriculumPrompt]] = {k.slug: [] for k in PROMPT_KINDS}
    for phase in get_curriculum_catalog().phases:
        for lesson in phase.lessons:
            for kind, text in PROMPT_FENCE.findall(lesson.markdown or ""):
                if kind not in by_kind:
                    continue
                by_kind[kind].append(
                    CurriculumPrompt(
                        text=text,
                        phase_order=phase.order,
                        phase_name=phase.name,
                        lesson_title=lesson.title,
                        lesson_url=f"/phase/{phase.order}/{lesson.slug}",
                    )
                )
    return tuple(
        PromptGroup(kind=kind, prompts=tuple(by_kind[kind.slug]))
        for kind in PROMPT_KINDS
        if by_kind[kind.slug]
    )


def get_phase_by_slug(slug: str) -> Phase | None:
    """Get a phase by its slug (e.g. ``phase1``)."""
    return get_curriculum_catalog().phases_by_slug.get(slug)


def get_curriculum_overview() -> tuple[PhaseOverview, ...]:
    """Get the lightweight phase overview for browse-level pages.

    Lesson titles only -- see ``PhaseOverview``.
    """
    catalog = get_curriculum_catalog()
    return tuple(
        PhaseOverview(
            order=phase.order,
            name=phase.name,
            slug=phase.slug,
            description=phase.description,
            short_description=phase.short_description,
            estimated_learning_time=phase.estimated_learning_time,
            estimated_project_time=phase.estimated_project_time,
            project_summary=phase.project_summary,
            completion_summary=phase.completion_summary,
            prerequisites=phase.prerequisites,
            required_for_graduation=phase.required_for_graduation,
            has_verification=bool(
                phase.hands_on_verification and phase.hands_on_verification.requirements
            ),
            lessons=[
                LessonOverview(title=lesson.title, slug=lesson.slug)
                for lesson in phase.lessons
            ],
        )
        for phase in catalog.phases
    )


def get_next_phase(order: int) -> Phase | None:
    """Return the phase immediately after ``order``."""
    candidates = [
        phase for phase in get_curriculum_catalog().phases if phase.order > order
    ]
    return min(candidates, key=lambda phase: phase.order) if candidates else None


def find_lesson_index(phase: Phase, lesson_slug: str) -> int | None:
    """Return the position of a lesson page in its phase."""
    return next(
        (i for i, lesson in enumerate(phase.lessons) if lesson.slug == lesson_slug),
        None,
    )


def get_requirements_by_phase_order() -> dict[int, list[HandsOnRequirement]]:
    """Get all requirements grouped by parent phase order."""
    catalog = get_curriculum_catalog()
    return {
        phase.order: list(catalog.requirements_by_phase_slug.get(phase.slug, ()))
        for phase in catalog.phases
        if catalog.requirements_by_phase_slug.get(phase.slug)
    }


def get_requirement_counts_by_phase() -> dict[int, int]:
    """Get the count of hands-on requirements per phase order."""
    catalog = get_curriculum_catalog()
    return {
        phase.order: len(catalog.requirements_by_phase_slug.get(phase.slug, ()))
        for phase in catalog.phases
    }
