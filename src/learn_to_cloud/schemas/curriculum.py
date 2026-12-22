"""Curriculum content models: phases and lessons."""

from typing import Self
from uuid import UUID

from pydantic import ConfigDict, Field, model_validator

from learn_to_cloud.schemas.base import FrozenModel, StrictFrozenModel
from learn_to_cloud.schemas.requirements import HandsOnRequirement


class Lesson(StrictFrozenModel):
    """A lesson in a phase: one authored Markdown page."""

    slug: str = Field(
        max_length=100,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    )
    title: str = Field(min_length=1)
    file: str = Field(min_length=1)
    study_prompt: str = Field(min_length=1, max_length=1000)
    # Compiled body: the loader fills this from ``file``; authors never set it.
    markdown: str | None = None


class PhaseHandsOnVerificationOverview(FrozenModel):
    """High-level hands-on verification overview for a phase (public summary)."""

    file: str | None = None
    markdown: str | None = None
    # Raw slug list from ``_phase.yaml`` (each resolves to
    # ``phase<N>/requirements/<slug>.yaml``). Preserved alongside the
    # resolved ``requirements`` list so cross-file validators can detect
    # a count mismatch (a slug whose file failed to load).
    requirement_slugs: list[str] = Field(default_factory=list)
    requirements: list[HandsOnRequirement] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_file(self) -> Self:
        if bool(self.file) != bool(self.markdown):
            raise ValueError("A verification file must have non-empty Markdown")
        return self


class TimeEstimate(FrozenModel):
    """A deliberately broad estimate for self-paced curriculum work."""

    minimum_hours: float = Field(ge=0)
    maximum_hours: float = Field(ge=0)

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if self.maximum_hours < self.minimum_hours:
            raise ValueError(
                "maximum_hours must be greater than or equal to minimum_hours"
            )
        return self


class AdditionalResource(FrozenModel):
    """An optional external resource recommended at the bottom of a phase."""

    title: str = Field(min_length=1)
    url: str = Field(min_length=1)
    description: str | None = None


class Phase(FrozenModel):
    """A phase in the curriculum.

    Phases use ``slug`` (e.g. ``"phase0"``) and ``order`` (int ``0..N``)
    as their human keys. The slug is what shows up in URLs and is the
    primary lookup key; ``order`` drives display ordering and is also
    used in URL paths today (``/phase/{order}``).
    """

    model_config = ConfigDict(frozen=True, extra="ignore")

    # Stable opaque identifier (issue #462).
    uuid: UUID
    name: str
    slug: str
    description: str = ""
    short_description: str = ""
    order: int = 0
    estimated_learning_time: TimeEstimate = Field(
        default_factory=lambda: TimeEstimate(minimum_hours=0, maximum_hours=0)
    )
    estimated_project_time: TimeEstimate = Field(
        default_factory=lambda: TimeEstimate(minimum_hours=0, maximum_hours=0)
    )
    project_summary: str = ""
    completion_summary: str = ""
    prerequisites: list[str] = Field(default_factory=list)
    required_for_graduation: bool = True
    hands_on_verification: PhaseHandsOnVerificationOverview | None = None
    lessons: list[Lesson] = Field(default_factory=list)
    additional_resources: list[AdditionalResource] = Field(default_factory=list)


class LessonOverview(FrozenModel):
    """Lesson title and page slug for the curriculum index."""

    title: str
    slug: str | None = None


class PhaseOverview(FrozenModel):
    """Browse-level phase summary for home/curriculum listing pages.

    Lesson titles only: no lesson bodies and no requirements.
    """

    order: int
    name: str
    slug: str
    description: str = ""
    short_description: str = ""
    estimated_learning_time: TimeEstimate = Field(
        default_factory=lambda: TimeEstimate(minimum_hours=0, maximum_hours=0)
    )
    estimated_project_time: TimeEstimate = Field(
        default_factory=lambda: TimeEstimate(minimum_hours=0, maximum_hours=0)
    )
    project_summary: str = ""
    completion_summary: str = ""
    prerequisites: list[str] = Field(default_factory=list)
    required_for_graduation: bool = True
    has_verification: bool = False
    lessons: list[LessonOverview] = Field(default_factory=list)
