"""Tests for verification workspace view data."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from learn_to_cloud.rendering.requirement_cards import CheckingCardContext
from learn_to_cloud.repositories.verification_attempt_repository import (
    AttemptHistoryProjection,
)
from learn_to_cloud.schemas.curriculum import (
    Phase,
    PhaseHandsOnVerificationOverview,
)
from learn_to_cloud.schemas.progress import (
    PhaseProgress,
    VerificationProgress,
)
from learn_to_cloud.schemas.verification import PhaseSubmissionContext
from learn_to_cloud.services.verification_page_service import (
    VerificationAttemptHistoryItem,
    build_anonymous_verification_workspace,
    get_phase_verification_workspace,
)
from tests.support.requirement_factories import (
    career_reflection_requirement,
    repo_fork_requirement,
)


@pytest.mark.unit
@pytest.mark.parametrize(
    "cause",
    [
        None,
        "Verification failed before recording a result.",
        "GitHub API error (503). Try again later.",
        "GitHub API error (401). Try again later.",
        "Network error connecting to GitHub. Try again later.",
    ],
)
def test_incomplete_history_explains_outcome_and_preserves_safe_cause(cause):
    item = VerificationAttemptHistoryItem(
        id=uuid4(),
        requirement=repo_fork_requirement(),
        outcome="server_error",
        validation_message=cause,
        feedback_tasks=[],
        feedback_passed=0,
        completed_at=None,
    )

    assert item.status_label == "Verification incomplete"
    assert item.status_variant == "warning"
    assert item.display_message is not None
    assert "Your work was not judged to have failed." in item.display_message
    assert "report the issue" in item.display_message
    if cause:
        assert cause in item.display_message
    else:
        assert "GitHub" not in item.display_message
        assert "temporary" not in item.display_message


@pytest.mark.unit
@pytest.mark.parametrize(
    ("outcome", "label"),
    [("failed", "Needs work"), ("succeeded", "Verified"), ("cancelled", "Cancelled")],
)
def test_other_history_outcomes_keep_their_message(outcome, label):
    item = VerificationAttemptHistoryItem(
        id=uuid4(),
        requirement=repo_fork_requirement(),
        outcome=outcome,
        validation_message="Saved outcome message.",
        feedback_tasks=[],
        feedback_passed=0,
        completed_at=None,
    )

    assert item.status_label == label
    assert item.display_message == "Saved outcome message."


def _phase_progress(
    *,
    verified: int,
    required: int,
) -> PhaseProgress:
    return PhaseProgress(
        verification=VerificationProgress(
            requirements_verified=verified,
            requirements_required=required,
        ),
    )


@pytest.mark.unit
async def test_phase_workspace_preserves_active_attempt_polling_state():
    requirement = repo_fork_requirement(slug="verify-repository")
    phase = Phase(
        uuid=uuid4(),
        order=4,
        name="Deploy",
        slug="phase4",
        hands_on_verification=PhaseHandsOnVerificationOverview(
            requirements=[requirement]
        ),
    )
    progress = _phase_progress(verified=0, required=1)
    active_attempt = SimpleNamespace(
        id=uuid4(),
        requirement_uuid=requirement.uuid,
    )
    repository = MagicMock(
        get_active_for_requirements=AsyncMock(return_value=[active_attempt]),
        list_terminal_history_for_requirements=AsyncMock(return_value=[]),
    )

    with (
        patch(
            "learn_to_cloud.services.verification_page_service.fetch_phase_progress",
            new=AsyncMock(return_value=progress),
        ),
        patch(
            "learn_to_cloud.services.verification_page_service.get_phase_submission_context",
            new=AsyncMock(
                return_value=PhaseSubmissionContext(
                    submissions_by_req={},
                    feedback_by_req={},
                )
            ),
        ),
        patch(
            "learn_to_cloud.services.verification_page_service.VerificationAttemptRepository",
            return_value=repository,
        ),
        patch(
            "learn_to_cloud.services.verification_page_service.is_phase_verification_locked",
            new=AsyncMock(return_value=(True, 3)),
        ),
    ):
        result = await get_phase_verification_workspace(
            AsyncMock(),
            user_id=42,
            phase=phase,
            github_username="learner",
        )

    card = result.card_contexts_by_req[requirement.slug]
    assert result.phase_progress is progress
    assert result.verification_locked is True
    assert result.prerequisite_phase_id == 3
    assert isinstance(card, CheckingCardContext)
    assert card.kind == "checking"
    assert card.verification_attempt_id == active_attempt.id
    repository.get_active_for_requirements.assert_awaited_once_with(
        42, {requirement.uuid: requirement}
    )
    repository.list_terminal_history_for_requirements.assert_awaited_once_with(
        42,
        {requirement.uuid: requirement},
        limit=11,
        offset=0,
    )


@pytest.mark.unit
@pytest.mark.parametrize("outcome", ["failed", "server_error"])
async def test_phase_workspace_maps_safe_history_and_suppresses_reflection_feedback(
    outcome,
):
    repository_requirement = repo_fork_requirement(slug="verify-repository")
    reflection_requirement = career_reflection_requirement(slug="career-reflection")
    phase = Phase(
        uuid=uuid4(),
        order=7,
        name="Career",
        slug="phase7",
        hands_on_verification=PhaseHandsOnVerificationOverview(
            requirements=[repository_requirement, reflection_requirement]
        ),
    )
    progress = _phase_progress(verified=0, required=2)
    completed_at = datetime.now(UTC)
    repository_attempt = AttemptHistoryProjection(
        id=uuid4(),
        requirement_uuid=repository_requirement.uuid,
        outcome=outcome,
        feedback_json=[
            {
                "task_name": "Repository",
                "passed": False,
                "feedback": "Add the required file.",
                "next_steps": "Commit the file and retry.",
            }
        ],
        validation_message="Repository evidence is incomplete.",
        completed_at=completed_at,
        error_code="evidence.total_limit" if outcome == "server_error" else None,
    )
    reflection_attempt = AttemptHistoryProjection(
        id=uuid4(),
        requirement_uuid=reflection_requirement.uuid,
        outcome="succeeded",
        feedback_json=[
            {
                "task_name": "Private reflection",
                "passed": True,
                "feedback": "Sensitive retained coaching.",
                "next_steps": "",
            }
        ],
        validation_message=None,
        completed_at=completed_at,
    )
    history_rows = [repository_attempt, reflection_attempt]
    history_rows.extend([repository_attempt] * 9)
    repository = MagicMock(
        get_active_for_requirements=AsyncMock(return_value=[]),
        list_terminal_history_for_requirements=AsyncMock(return_value=history_rows),
    )

    with (
        patch(
            "learn_to_cloud.services.verification_page_service.fetch_phase_progress",
            new=AsyncMock(return_value=progress),
        ),
        patch(
            "learn_to_cloud.services.verification_page_service.get_phase_submission_context",
            new=AsyncMock(
                return_value=PhaseSubmissionContext(
                    submissions_by_req={},
                    feedback_by_req={},
                )
            ),
        ),
        patch(
            "learn_to_cloud.services.verification_page_service.VerificationAttemptRepository",
            return_value=repository,
        ),
        patch(
            "learn_to_cloud.services.verification_page_service.is_phase_verification_locked",
            new=AsyncMock(return_value=(False, None)),
        ),
    ):
        result = await get_phase_verification_workspace(
            AsyncMock(),
            user_id=42,
            phase=phase,
            github_username="learner",
            history_page=2,
        )

    assert result.history.page == 2
    assert result.history.has_previous is True
    assert result.history.has_next is True
    assert len(result.history.items) == 10
    first = result.history.items[0]
    if outcome == "server_error":
        assert first.status_label == "Verification incomplete"
        assert first.status_variant == "warning"
        assert first.error_code == "evidence.total_limit"
        assert first.display_message is not None
        assert "Retrying unchanged work may not help." in first.display_message
        assert first.feedback_tasks == []
        assert first.feedback_passed == 0
    else:
        assert first.status_label == "Needs work"
        assert first.status_variant == "error"
        assert first.feedback_tasks[0].message == "Add the required file."
    assert first.completed_at == completed_at
    reflection = result.history.items[1]
    assert reflection.feedback_tasks == []
    assert reflection.feedback_passed == 0
    repository.list_terminal_history_for_requirements.assert_awaited_once_with(
        42,
        {
            repository_requirement.uuid: repository_requirement,
            reflection_requirement.uuid: reflection_requirement,
        },
        limit=11,
        offset=10,
    )


@pytest.mark.unit
def test_anonymous_workspace_lists_requirements_without_personal_state():
    requirement = repo_fork_requirement(slug="verify-repository")
    phase = Phase(
        uuid=uuid4(),
        order=4,
        name="Deploy",
        slug="phase4",
        hands_on_verification=PhaseHandsOnVerificationOverview(
            requirements=[requirement]
        ),
    )

    workspace = build_anonymous_verification_workspace(phase)

    assert workspace.requirements == [requirement]
    assert workspace.card_contexts_by_req == {}
    assert workspace.verification_locked is False
    assert workspace.prerequisite_phase_id is None
    assert workspace.history.items == []
    verification = workspace.phase_progress.verification
    assert (verification.requirements_verified, verification.requirements_required) == (
        0,
        1,
    )
    assert workspace.phase_progress.is_complete is False
