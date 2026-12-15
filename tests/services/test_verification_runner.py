"""Exercise verification worker orchestration without attempt retries."""

import asyncio
from unittest.mock import AsyncMock, Mock, call
from uuid import uuid4

import pytest

from learn_to_cloud.schemas.verification import ValidationResult
from learn_to_cloud.services import verification_runner as runner
from learn_to_cloud.verification.attempt_types import (
    PreparedVerificationAttempt,
    VerificationRunResult,
)
from learn_to_cloud.verification.submission_values import submitted_value_from_raw
from tests.support.requirement_factories import devops_verification_requirement


@pytest.fixture
def execution(monkeypatch):
    requirement = devops_verification_requirement()
    attempt = PreparedVerificationAttempt(
        id=uuid4(),
        user_id=1,
        github_username="alice",
        requirement=requirement,
        submitted_value=submitted_value_from_raw(
            requirement, "https://github.com/alice/journal"
        ),
    )
    run_result = VerificationRunResult(
        attempt=attempt,
        validation_result=ValidationResult(is_valid=True, message="Complete"),
    )
    calls = Mock()
    calls.prepare = AsyncMock(return_value=attempt)
    calls.verify = AsyncMock(return_value=run_result)
    calls.finalize = AsyncMock()
    monkeypatch.setattr(runner, "prepare_verification_attempt", calls.prepare)
    monkeypatch.setattr(runner, "run_verification", calls.verify)
    monkeypatch.setattr(runner, "finalize_verification_attempt", calls.finalize)
    return attempt, run_result, calls, Mock()


async def test_verification_result_finalizes_unchanged(execution):
    attempt, result, calls, session_maker = execution

    await runner.execute_verification_attempt(attempt.id, session_maker=session_maker)

    assert calls.mock_calls == [
        call.prepare(attempt.id, session_maker=session_maker),
        call.verify(attempt),
        call.finalize(result, session_maker=session_maker),
    ]
    assert calls.finalize.call_args.args[0] is result


@pytest.mark.parametrize("stage", ["prepare", "verify", "finalize"])
@pytest.mark.parametrize("cancelled", [False, True])
async def test_unexpected_errors_and_cancellation_reach_worker_without_retry(
    execution, stage, cancelled
):
    attempt, _, calls, session_maker = execution
    error = asyncio.CancelledError() if cancelled else RuntimeError("private detail")
    mock = getattr(calls, stage)
    mock.side_effect = error

    with pytest.raises(type(error)) as caught:
        await runner.execute_verification_attempt(
            attempt.id, session_maker=session_maker
        )

    assert caught.value is error
    mock.assert_awaited_once()
    if stage != "finalize":
        calls.finalize.assert_not_awaited()
