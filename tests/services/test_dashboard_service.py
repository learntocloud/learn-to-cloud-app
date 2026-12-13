"""Unit tests for dashboard_service.

Tests cover:
- _build_phase_summary builds PhaseSummaryData correctly
- Authenticated dashboard returns correct progress and continue_phase
- Program-complete dashboard has no continue_phase
- Query-count regression against a real DB (curriculum read-shapes refactor)
"""

from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncSession

from learn_to_cloud.models import (
    User,
    VerificationAttempt,
    utcnow,
)
from learn_to_cloud.schemas.curriculum import PhaseOverview
from learn_to_cloud.schemas.progress import (
    PhaseProgress,
    PhaseProgressData,
    UserProgress,
    VerificationProgress,
)
from learn_to_cloud.services.dashboard_service import (
    _build_phase_summary,
    get_dashboard_data,
)
from learn_to_cloud.services.requirements import load_requirement_index
from tests.support.sql import captured_statements

# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------


def _make_phase(phase_id: int, name: str = "", slug: str = "") -> PhaseOverview:
    """Create a minimal PhaseOverview for testing."""
    return PhaseOverview(
        name=name or f"Phase {phase_id}",
        slug=slug or f"phase{phase_id}",
        order=phase_id,
        topics=[],
    )


def _make_phase_progress(
    *,
    hands_on_validated: int = 0,
    hands_on_required: int = 1,
) -> PhaseProgress:
    return PhaseProgress(
        verification=VerificationProgress(
            requirements_verified=hands_on_validated,
            requirements_required=hands_on_required,
        ),
    )


# ---------------------------------------------------------------------------
# _build_phase_summary
# ---------------------------------------------------------------------------


@pytest.mark.unit
class TestBuildPhaseSummary:
    def test_without_progress(self):
        phase = _make_phase(0)
        result = _build_phase_summary(phase, None)
        assert result.order == 0
        assert result.progress is None

    def test_with_progress(self):
        phase = _make_phase(1)
        progress_data = PhaseProgressData(
            verification=VerificationProgress(
                requirements_verified=1, requirements_required=1
            ),
            status="in_progress",
        )
        result = _build_phase_summary(phase, progress_data)
        assert result.progress is not None
        assert result.progress.verification.requirements_verified == 1

    def test_maps_all_phase_fields(self):
        phase = PhaseOverview(
            name="Networking",
            slug="phase2",
            description="Learn networking",
            short_description="Networking basics",
            order=2,
            topics=[],
        )
        result = _build_phase_summary(phase, None)
        assert result.name == "Networking"
        assert result.order == 2


# ---------------------------------------------------------------------------
# get_dashboard_data — authenticated
# ---------------------------------------------------------------------------


@pytest.mark.unit
class TestGetDashboardDataAuthenticated:
    @pytest.mark.asyncio
    async def test_zero_activity_has_no_continue_phase(self):
        """A fresh learner sees the dashboard start state, not Resume."""
        phases = (_make_phase(0), _make_phase(1))
        user_progress = UserProgress(
            phases={
                0: _make_phase_progress(),
                1: _make_phase_progress(),
            },
            total_phases=2,
        )
        progress_data = PhaseProgressData(
            verification=VerificationProgress(
                requirements_verified=0, requirements_required=1
            ),
            status="not_started",
        )

        with (
            patch(
                "learn_to_cloud.services.dashboard_service.get_curriculum_overview",
                autospec=True,
                return_value=phases,
            ),
            patch(
                "learn_to_cloud.services.dashboard_service.fetch_user_progress",
                autospec=True,
                return_value=user_progress,
            ),
            patch(
                "learn_to_cloud.services.dashboard_service.phase_progress_to_data",
                autospec=True,
                return_value=progress_data,
            ),
        ):
            result = await get_dashboard_data(db=AsyncMock(), user_id=42)

        assert result.continue_phase is None

    @pytest.mark.asyncio
    async def test_partial_progress_has_continue_phase(self):
        """User with incomplete phase 0 gets continue_phase pointing at its page."""
        phases = (_make_phase(0), _make_phase(1))
        user_progress = UserProgress(
            phases={
                0: _make_phase_progress(hands_on_validated=1, hands_on_required=2),
                1: _make_phase_progress(),
            },
            total_phases=2,
        )
        progress_data = PhaseProgressData(
            verification=VerificationProgress(
                requirements_verified=0, requirements_required=1
            ),
            status="in_progress",
        )

        with (
            patch(
                "learn_to_cloud.services.dashboard_service.get_curriculum_overview",
                autospec=True,
                return_value=phases,
            ),
            patch(
                "learn_to_cloud.services.dashboard_service.fetch_user_progress",
                autospec=True,
                return_value=user_progress,
            ),
            patch(
                "learn_to_cloud.services.dashboard_service.phase_progress_to_data",
                autospec=True,
                return_value=progress_data,
            ),
        ):
            result = await get_dashboard_data(db=AsyncMock(), user_id=42)

        assert result.continue_phase is not None
        assert result.continue_phase.destination_url == "/phase/0"
        assert result.continue_phase.label == "Phase 0: Phase 0"

    @pytest.mark.asyncio
    async def test_program_complete_no_continue_phase(self):
        """All phases complete → is_program_complete=True, continue_phase=None."""
        phases = (_make_phase(0),)
        user_progress = UserProgress(
            phases={
                0: _make_phase_progress(hands_on_validated=1, hands_on_required=1),
            },
            total_phases=1,
        )
        progress_data = PhaseProgressData(
            verification=VerificationProgress(
                requirements_verified=1, requirements_required=1
            ),
            status="completed",
        )

        with (
            patch(
                "learn_to_cloud.services.dashboard_service.get_curriculum_overview",
                autospec=True,
                return_value=phases,
            ),
            patch(
                "learn_to_cloud.services.dashboard_service.fetch_user_progress",
                autospec=True,
                return_value=user_progress,
            ),
            patch(
                "learn_to_cloud.services.dashboard_service.phase_progress_to_data",
                autospec=True,
                return_value=progress_data,
            ),
        ):
            result = await get_dashboard_data(db=AsyncMock(), user_id=42)

        assert result.is_program_complete is True
        assert result.continue_phase is None

    @pytest.mark.asyncio
    async def test_phase_without_progress_gets_none(self):
        """Phase with no matching progress entry gets progress=None."""
        phases = (_make_phase(0), _make_phase(1))
        # Only phase 0 has progress data
        user_progress = UserProgress(
            phases={
                0: _make_phase_progress(hands_on_validated=1, hands_on_required=2),
            },
            total_phases=2,
        )
        progress_data = PhaseProgressData(
            verification=VerificationProgress(
                requirements_verified=0, requirements_required=1
            ),
            status="in_progress",
        )

        with (
            patch(
                "learn_to_cloud.services.dashboard_service.get_curriculum_overview",
                autospec=True,
                return_value=phases,
            ),
            patch(
                "learn_to_cloud.services.dashboard_service.fetch_user_progress",
                autospec=True,
                return_value=user_progress,
            ),
            patch(
                "learn_to_cloud.services.dashboard_service.phase_progress_to_data",
                autospec=True,
                return_value=progress_data,
            ),
        ):
            result = await get_dashboard_data(db=AsyncMock(), user_id=42)

        # Phase 1 should have progress=None since it's not in user_progress.phases
        phase1_summary = next(p for p in result.phases if p.order == 1)
        assert phase1_summary.progress is None


# ---------------------------------------------------------------------------
# get_dashboard_data — query-count regression against a real DB
#
# This is the exact scenario the curriculum read-shapes refactor targeted:
# visiting /dashboard repeatedly should never re-fetch full curriculum
# content, and should scale with the number of phases (small, fixed), not
# with the number of requirements.
# ---------------------------------------------------------------------------


@pytest.mark.integration
class TestGetDashboardDataQueryCount:
    @pytest.mark.asyncio
    async def test_dashboard_query_count_does_not_scale_with_curriculum_size(
        self, db_session: AsyncSession
    ) -> None:
        """Query count stays small and fixed, regardless of curriculum size.

        Seeds the real curriculum, succeeds one requirement for a user via
        the authoritative ``verification_attempts`` table, then asserts the
        whole /dashboard flow stays at one query, regardless of how many
        requirements the curriculum has.
        """
        user = User(id=1, github_username="octocat")
        db_session.add(user)
        await db_session.flush()

        req_index = load_requirement_index()
        first_phase_order = min(req_index.by_phase_order)
        reqs = req_index.requirements_for_phase(first_phase_order)
        if reqs:
            db_session.add(
                VerificationAttempt(
                    user_id=user.id,
                    requirement_uuid=reqs[0].uuid,
                    snapshot_source="reconstructed",
                    submission_value_kind="github_url",
                    submitted_value="https://github.com/octocat/repo",
                    outcome="succeeded",
                    completed_at=utcnow(),
                )
            )

        await db_session.flush()

        with captured_statements(Engine) as statements:
            result = await get_dashboard_data(db_session, user_id=user.id)

        assert result.total_phases > 0
        assert len(statements) == 1
