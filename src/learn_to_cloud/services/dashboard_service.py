"""Dashboard service.

Provides phase listing with user progress and summary stats
for the dashboard page.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from learn_to_cloud.curriculum.reads import get_curriculum_overview
from learn_to_cloud.schemas.curriculum import PhaseOverview
from learn_to_cloud.schemas.progress import (
    ContinuePhaseData,
    DashboardData,
    PhaseProgressData,
    PhaseSummaryData,
)
from learn_to_cloud.services.progress_service import (
    fetch_user_progress,
    phase_progress_to_data,
)


def _build_phase_summary(
    phase: PhaseOverview,
    progress_data: PhaseProgressData | None,
) -> PhaseSummaryData:
    """Build PhaseSummaryData from a PhaseOverview and computed progress."""
    return PhaseSummaryData(
        order=phase.order,
        name=phase.name,
        required_for_graduation=phase.required_for_graduation,
        progress=progress_data,
    )


async def get_dashboard_data(
    db: AsyncSession,
    user_id: int,
) -> DashboardData:
    """Build dashboard progress and the learner's continue destination."""
    phases = get_curriculum_overview()

    user_progress = await fetch_user_progress(db, user_id, phase_overview=phases)

    phase_summaries = [
        _build_phase_summary(
            phase,
            phase_progress_to_data(progress)
            if (progress := user_progress.phases.get(phase.order))
            else None,
        )
        for phase in phases
    ]

    continue_phase: ContinuePhaseData | None = None
    has_activity = any(
        progress.verification.requirements_verified > 0
        for progress in user_progress.phases.values()
    )
    is_program_complete = bool(phases) and user_progress.is_program_complete
    if not is_program_complete and has_activity:
        current_id = user_progress.current_phase
        current = next((p for p in phases if p.order == current_id), None)
        if current is not None:
            continue_phase = ContinuePhaseData(
                destination_url=f"/phase/{current.order}",
                label=f"Phase {current.order}: {current.name}",
            )

    return DashboardData(
        phases=phase_summaries,
        phases_completed=user_progress.phases_completed,
        total_phases=user_progress.total_phases,
        is_program_complete=is_program_complete,
        continue_phase=continue_phase,
        optional_phases=[
            phase for phase in phase_summaries if not phase.required_for_graduation
        ],
    )
