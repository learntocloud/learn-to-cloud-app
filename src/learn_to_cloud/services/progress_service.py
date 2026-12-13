"""Centralized progress tracking module.

Progress is a derived value, not stored state:

    verification_progress = current catalog requirements succeeded / current
        catalog requirements (only a ``succeeded`` attempt counts)

A phase is complete when its verification is complete (see
``PhaseProgress.is_complete``). Verification state comes from its
authoritative table. Curriculum shape comes from the packaged in-memory catalog.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from learn_to_cloud.curriculum.catalog import get_curriculum_catalog
from learn_to_cloud.curriculum.reads import get_curriculum_overview
from learn_to_cloud.schemas.curriculum import Phase, PhaseOverview
from learn_to_cloud.schemas.progress import (
    PhaseProgress,
    PhaseProgressData,
    UserProgress,
    VerificationProgress,
)
from learn_to_cloud.services.progress_reads import resolve_succeeded_requirement_uuids
from learn_to_cloud.services.requirements import load_requirement_index


def _count_by_phase(
    uuids: Iterable[UUID], phase_order_by_uuid: Mapping[UUID, int]
) -> dict[int, int]:
    counts: dict[int, int] = defaultdict(int)
    for uuid in uuids:
        phase_order = phase_order_by_uuid.get(uuid)
        if phase_order is not None:
            counts[phase_order] += 1
    return counts


async def fetch_user_progress(
    db: AsyncSession,
    user_id: int,
    *,
    phase_overview: tuple[PhaseOverview, ...] | None = None,
) -> UserProgress:
    """Fetch complete progress data for a user, via authoritative learner-state reads.

    Reads only succeeded ``verification_attempts`` requirement UUIDs for this
    user, then groups them by phase order in Python using the packaged
    catalog's ``phase_order_by_requirement_uuid`` map. A stale/retired UUID
    (not in the catalog) is simply absent from that map and drops out.

    Args:
        db: Database session.
        user_id: User identifier.
        phase_overview: Optional pre-loaded phase overview (e.g. by the
            dashboard service), to avoid a redundant lookup.

    Returns a UserProgress object with all phase completion data.
    """
    if phase_overview is None:
        phase_overview = get_curriculum_overview()

    req_index = load_requirement_index()
    catalog = get_curriculum_catalog()

    succeeded_req_uuids = await resolve_succeeded_requirement_uuids(
        db, user_id, catalog.active_requirement_uuids
    )
    succeeded_by_phase = _count_by_phase(
        succeeded_req_uuids, catalog.phase_order_by_requirement_uuid
    )

    phase_progress_map: dict[int, PhaseProgress] = {}
    for phase in phase_overview:
        phase_progress_map[phase.order] = PhaseProgress(
            verification=VerificationProgress(
                requirements_verified=succeeded_by_phase.get(phase.order, 0),
                requirements_required=len(
                    req_index.requirements_for_phase(phase.order)
                ),
            ),
        )

    return UserProgress(
        phases=phase_progress_map,
        total_phases=sum(phase.required_for_graduation for phase in phase_overview),
        required_phase_orders=frozenset(
            phase.order for phase in phase_overview if phase.required_for_graduation
        ),
    )


async def fetch_phase_progress(
    db: AsyncSession,
    user_id: int,
    phase: Phase,
) -> PhaseProgress:
    """Compute verification progress for a single phase.

    Derives requirement ids from the passed ``phase`` object so we never
    re-load the curriculum here.
    """
    current_req_uuids: set[UUID] = set()
    if phase.hands_on_verification:
        current_req_uuids = {r.uuid for r in phase.hands_on_verification.requirements}
    hands_on_required = len(current_req_uuids)

    hands_on_validated = 0
    if hands_on_required > 0:
        succeeded = await resolve_succeeded_requirement_uuids(
            db, user_id, current_req_uuids
        )
        hands_on_validated = len(succeeded)

    return PhaseProgress(
        verification=VerificationProgress(
            requirements_verified=hands_on_validated,
            requirements_required=hands_on_required,
        ),
    )


def phase_progress_to_data(progress: PhaseProgress) -> PhaseProgressData:
    """Convert PhaseProgress to PhaseProgressData response model."""
    return PhaseProgressData(
        verification=progress.verification,
        status=progress.status,
    )
