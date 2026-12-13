"""Learner progress and dashboard models."""

from pydantic import Field, computed_field

from learn_to_cloud.schemas.base import FrozenModel


class VerificationProgress(FrozenModel):
    """A learner's succeeded-attempt progress, scoped to current requirements.

    ``requirements_verified`` intersects distinct requirement UUIDs with a
    ``succeeded`` ``verification_attempts`` outcome against the catalog's
    current active requirement UUIDs -- a ``failed``/``server_error``/
    ``cancelled`` outcome never counts, and a retired requirement UUID never
    inflates progress.
    """

    requirements_verified: int
    requirements_required: int

    @computed_field
    @property
    def is_complete(self) -> bool:
        """A zero-requirement phase is verification-complete by definition."""
        return self.requirements_verified >= self.requirements_required

    @computed_field
    @property
    def percentage(self) -> float:
        if self.requirements_required == 0:
            return 100.0
        return round(
            min(100.0, (self.requirements_verified / self.requirements_required) * 100),
            1,
        )


class PhaseProgressData(FrozenModel):
    """Progress status for a phase (service-layer response model)."""

    verification: VerificationProgress
    status: str  # "not_started", "in_progress", "completed"


class PhaseSummaryData(FrozenModel):
    """Phase summary data for the dashboard (service-layer response model).

    Trimmed to exactly what ``dashboard.html`` renders: order, name,
    and progress. Full phase content (description,
    capstone, requirements) belongs to the phase detail view, not the
    dashboard list.
    """

    order: int
    name: str
    required_for_graduation: bool = True
    progress: PhaseProgressData | None = None


class ContinuePhaseData(FrozenModel):
    """Where the dashboard's "Continue" action should take the learner.

    ``destination_url`` is the first incomplete phase's page, so templates
    never need to re-derive a phase link from separate id/order/slug fields.
    """

    destination_url: str
    label: str


class DashboardData(FrozenModel):
    """Complete dashboard payload (service-layer response model)."""

    phases: list[PhaseSummaryData]
    phases_completed: int
    total_phases: int
    is_program_complete: bool
    continue_phase: ContinuePhaseData | None = None
    optional_phases: list[PhaseSummaryData] = Field(default_factory=list)


class PhaseProgress(FrozenModel):
    """User's progress for a single phase.

    A phase is complete when every current verification requirement has a
    succeeded attempt. Reading lessons does not count toward completion.
    """

    verification: VerificationProgress

    @computed_field
    @property
    def is_complete(self) -> bool:
        """Phase is complete when its verification is complete."""
        return self.verification.is_complete

    @computed_field
    @property
    def status(self) -> str:
        """Phase status: ``not_started``, ``in_progress``, or ``completed``.

        A phase with zero requirements is ``not_started``: labelling that
        trivial completion as "complete" would misrepresent a phase the
        learner has not touched.
        """
        if self.verification.requirements_required == 0:
            return "not_started"
        if self.is_complete:
            return "completed"
        if self.verification.requirements_verified > 0:
            return "in_progress"
        return "not_started"


class UserProgress(FrozenModel):
    """Complete progress summary for a user."""

    phases: dict[int, PhaseProgress]
    total_phases: int
    required_phase_orders: frozenset[int] = frozenset()

    @property
    def graduation_phase_orders(self) -> frozenset[int]:
        """Phase orders that count toward curriculum graduation."""
        return self.required_phase_orders or frozenset(self.phases)

    @computed_field
    @property
    def phases_completed(self) -> int:
        """Count completed phases that are required for graduation."""
        return sum(
            1
            for order, progress in self.phases.items()
            if order in self.graduation_phase_orders and progress.is_complete
        )

    @computed_field
    @property
    def current_phase(self) -> int:
        """First incomplete required phase, or the last required phase."""
        required_orders = sorted(self.graduation_phase_orders)
        for phase_id in required_orders:
            if not self.phases[phase_id].is_complete:
                return phase_id
        return required_orders[-1] if required_orders else 0

    @computed_field
    @property
    def is_program_complete(self) -> bool:
        """True if all graduation-required phases are completed."""
        return self.phases_completed >= self.total_phases
