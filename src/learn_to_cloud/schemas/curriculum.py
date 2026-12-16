"""Curriculum content models: phases and lessons."""

from enum import StrEnum
from typing import Self
from uuid import UUID

from pydantic import ConfigDict, Field, field_validator, model_validator

from learn_to_cloud.schemas.base import FrozenModel
from learn_to_cloud.schemas.requirements import HandsOnRequirement


class LessonAction(StrEnum):
    """Categorical action label for a lesson.

    Authored in YAML as ``action: Practice``. The validator also accepts
    the legacy ``'Practice:'`` form and normalizes both to the lowercase
    enum value at load time.
    """

    BUILD = "build"
    EXPLORE = "explore"
    NOTE = "note"
    PRACTICE = "practice"
    READ = "read"
    REFLECT = "reflect"
    REVIEW = "review"
    WATCH = "watch"

    @property
    def label(self) -> str:
        """Display label shown inside the badge (e.g. ``Practice``)."""
        return self.value.capitalize()


class TipType(StrEnum):
    """Categorical type for a callout/tip attached to a lesson."""

    TIP = "tip"
    NOTE = "note"
    WARNING = "warning"
    IMPORTANT = "important"


def _normalize_lesson_action(raw: str) -> LessonAction | None:
    """Normalize a YAML action label, returning None for an empty string."""
    cleaned = raw.strip().rstrip(":").strip().lower()
    if not cleaned:
        return None
    try:
        return LessonAction(cleaned)
    except ValueError as exc:
        allowed = ", ".join(a.value for a in LessonAction)
        raise ValueError(f"Unknown lesson action {raw!r}; allowed: {allowed}") from exc


class ProviderOption(FrozenModel):
    """Cloud provider or platform-specific option for a lesson."""

    provider: str
    title: str
    url: str
    description: str | None = None


class TipItem(FrozenModel):
    """A tip, note, or warning callout for a lesson."""

    type: TipType = TipType.TIP
    text: str


class Lesson(FrozenModel):
    """A lesson in a phase: an in-app Markdown page or an inline resource."""

    slug: str | None = Field(
        default=None,
        max_length=100,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    )
    action: LessonAction | None = None
    title: str = Field(min_length=1)
    url: str | None = None
    file: str | None = None
    markdown: str | None = None
    description: str | None = None
    code: str | None = None
    options: list[ProviderOption] = Field(default_factory=list)
    checklist: list[str] = Field(default_factory=list)
    tips: list[TipItem] = Field(default_factory=list)
    study_prompt: str | None = Field(default=None, min_length=1, max_length=1000)

    @model_validator(mode="after")
    def validate_page(self) -> Self:
        if self.file and self.url:
            raise ValueError("A lesson cannot have both a file and a URL")
        if self.study_prompt and not self.file:
            raise ValueError("Only a lesson with a file can have a study prompt")
        if bool(self.file) != bool(self.markdown):
            raise ValueError("A lesson file must have non-empty Markdown")
        if bool(self.file) != bool(self.slug):
            raise ValueError(
                "A lesson file must have a slug, and other lessons must not"
            )
        if self.file and self.has_inline_body:
            raise ValueError("A lesson with a file keeps its content in the file")
        return self

    @property
    def has_inline_body(self) -> bool:
        return bool(
            self.description or self.code or self.options or self.checklist or self.tips
        )

    @property
    def has_page(self) -> bool:
        """Whether this lesson renders as its own page."""
        return bool(self.markdown)

    @field_validator("action", mode="before")
    @classmethod
    def _normalize_action(cls, value: object) -> LessonAction | None:
        if isinstance(value, LessonAction) or value is None:
            return value
        if isinstance(value, str):
            return _normalize_lesson_action(value)
        raise TypeError(f"action must be a string or LessonAction, got {type(value)}")

    @property
    def sorted_options(self) -> list[ProviderOption]:
        """Options sorted by canonical provider order (Azure, AWS, GCP, ...).

        Implemented as a plain ``@property`` rather than ``@computed_field``
        so the serialized payload doesn't grow a duplicate list. Lists
        are small (~3 items) so recomputing per render is negligible.
        """
        return sorted(self.options, key=_provider_sort_key)


def _provider_sort_key(option: ProviderOption) -> tuple[int, str]:
    """Canonical provider ordering: Azure → AWS → GCP → everything else."""
    key = (option.provider or "").strip().lower()
    if key == "azure":
        return (0, key)
    if key == "aws":
        return (1, key)
    if key == "gcp":
        return (2, key)
    return (3, key)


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


class Phase(FrozenModel):
    """A phase in the curriculum.

    Phases use ``slug`` (e.g. ``"phase0"``) and ``order`` (int ``0..7``)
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
