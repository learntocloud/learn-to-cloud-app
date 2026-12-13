"""Unit tests for progress_service.

Tests cover:
- verification-only phase status and completion
- fetch_user_progress DB assembly from authoritative learner state
- fetch_phase_progress, including zero-requirement phases
"""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from learn_to_cloud.schemas.curriculum import (
    Phase,
    PhaseHandsOnVerificationOverview,
    PhaseOverview,
)
from learn_to_cloud.schemas.progress import (
    PhaseProgress,
    UserProgress,
    VerificationProgress,
)
from learn_to_cloud.services.progress_service import (
    fetch_phase_progress,
    fetch_user_progress,
    phase_progress_to_data,
)
from learn_to_cloud.services.requirements import RequirementIndex
from tests.support.requirement_factories import journal_api_verifier_requirement


def _phase_progress(verified: int, required: int) -> PhaseProgress:
    return PhaseProgress(
        verification=VerificationProgress(
            requirements_verified=verified, requirements_required=required
        )
    )


def _make_phase(phase_id: int = 0, *, with_requirement: bool = False) -> Phase:
    phase = Phase(
        uuid=uuid4(), name=f"Phase {phase_id}", slug=f"phase{phase_id}", order=phase_id
    )
    if not with_requirement:
        return phase
    req = journal_api_verifier_requirement(slug="req1", name="R", description="d")
    return phase.model_copy(
        update={
            "hands_on_verification": PhaseHandsOnVerificationOverview(
                requirements=[req]
            )
        }
    )


def test_optional_phase_does_not_block_program_completion() -> None:
    progress = UserProgress(
        phases={0: _phase_progress(1, 1), 1: _phase_progress(0, 1)},
        total_phases=1,
        required_phase_orders=frozenset({0}),
    )

    assert progress.phases_completed == 1
    assert progress.is_program_complete is True
    assert progress.current_phase == 0


@pytest.mark.unit
@pytest.mark.parametrize(
    ("verified", "required", "status", "is_complete"),
    [
        (2, 2, "completed", True),
        (1, 2, "in_progress", False),
        (0, 2, "not_started", False),
        # A phase without requirements has nothing to show as complete.
        (0, 0, "not_started", True),
    ],
)
def test_phase_status_follows_verification(verified, required, status, is_complete):
    progress = _phase_progress(verified, required)

    assert progress.status == status
    assert progress.is_complete is is_complete
    assert phase_progress_to_data(progress).status == status


@pytest.mark.unit
class TestFetchUserProgress:
    @pytest.mark.asyncio
    async def test_groups_succeeded_requirements_and_ignores_stale_uuids(self):
        phase_overview = (
            PhaseOverview(name="Phase 0", slug="phase0", order=0),
            PhaseOverview(name="Phase 1", slug="phase1", order=1),
        )
        current_req_uuid = uuid4()
        fake_catalog = MagicMock(
            active_requirement_uuids=frozenset({current_req_uuid}),
            phase_order_by_requirement_uuid={current_req_uuid: 1},
        )

        with (
            patch(
                "learn_to_cloud.services.progress_service.load_requirement_index",
                return_value=RequirementIndex(),
            ),
            patch(
                "learn_to_cloud.services.progress_service.get_curriculum_catalog",
                return_value=fake_catalog,
            ),
            patch(
                "learn_to_cloud.services.progress_service.resolve_succeeded_requirement_uuids",
                new=AsyncMock(return_value={current_req_uuid, uuid4()}),
            ),
        ):
            result = await fetch_user_progress(
                AsyncMock(), user_id=1, phase_overview=phase_overview
            )

        assert result.phases[0].verification.requirements_verified == 0
        assert result.phases[1].verification.requirements_verified == 1


@pytest.mark.unit
class TestFetchPhaseProgress:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("succeeded", [False, True])
    async def test_completion_follows_verification(self, succeeded):
        phase = _make_phase(3, with_requirement=True)
        assert phase.hands_on_verification is not None
        req = phase.hands_on_verification.requirements[0]

        with patch(
            "learn_to_cloud.services.progress_service.resolve_succeeded_requirement_uuids",
            new=AsyncMock(return_value={req.uuid} if succeeded else set()),
        ):
            result = await fetch_phase_progress(AsyncMock(), user_id=1, phase=phase)

        assert result.verification.requirements_required == 1
        assert result.verification.requirements_verified == int(succeeded)
        assert result.is_complete is succeeded

    @pytest.mark.asyncio
    async def test_zero_requirement_phase_skips_db(self):
        resolve = AsyncMock(return_value=set())
        with patch(
            "learn_to_cloud.services.progress_service.resolve_succeeded_requirement_uuids",
            new=resolve,
        ):
            result = await fetch_phase_progress(
                AsyncMock(), user_id=1, phase=_make_phase(0)
            )

        assert result.verification.requirements_required == 0
        assert result.status == "not_started"
        resolve.assert_not_awaited()
