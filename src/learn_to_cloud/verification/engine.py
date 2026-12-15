"""Run and trace a submission's verification check."""

from __future__ import annotations

from typing import assert_never

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from learn_to_cloud.models import SubmissionType
from learn_to_cloud.schemas.verification import ValidationResult
from learn_to_cloud.verification.attempt_types import (
    PreparedVerificationAttempt,
    VerificationRunResult,
)
from learn_to_cloud.verification.ci_status import verify_ci_status
from learn_to_cloud.verification.deployed_api import validate_deployed_api
from learn_to_cloud.verification.devops_verification import verify_devops_pipeline
from learn_to_cloud.verification.github_api import GitHub, GitHubClient
from learn_to_cloud.verification.github_profile import (
    validate_profile_readme,
    validate_repo_fork,
)
from learn_to_cloud.verification.repository_ownership import (
    OwnedRepository,
    check_repository_ownership,
)
from learn_to_cloud.verification.security_scanning import verify_security_scanning
from learn_to_cloud.verification.submission_values import (
    DeployedUrlValue,
    SubmittedValue,
    TokenValue,
)
from learn_to_cloud.verification.token_base import (
    verify_ctf_token,
    verify_networking_token,
)

_tracer = trace.get_tracer(__name__)

_USERNAME_OPTIONAL = frozenset(
    {SubmissionType.DEPLOYED_API, SubmissionType.CAREER_REFLECTION}
)


def _result_state(result: ValidationResult) -> str:
    if result.is_valid:
        return "passed"
    if not result.verification_completed:
        return "unavailable"
    return "failed"


def _value[T: SubmittedValue](job: PreparedVerificationAttempt, kind: type[T]) -> T:
    value = job.submitted_value
    if not isinstance(value, kind):
        raise TypeError(f"{job.requirement.submission_type} requires {kind.__name__}")
    return value


def _owned(repository: OwnedRepository | None) -> OwnedRepository:
    if repository is None:
        raise ValueError("Repository check ran without an ownership-verified target")
    return repository


async def _dispatch(
    job: PreparedVerificationAttempt,
    repository: OwnedRepository | None,
    github: GitHub,
) -> ValidationResult:
    username = job.github_username or ""
    submission_type = job.requirement.submission_type
    match submission_type:
        case SubmissionType.PROFILE_README:
            _owned(repository)
            result = validate_profile_readme()
        case SubmissionType.REPO_FORK:
            result = validate_repo_fork(_owned(repository))
        case SubmissionType.CTF_TOKEN:
            result = verify_ctf_token(_value(job, TokenValue).token, username)
        case SubmissionType.NETWORKING_TOKEN:
            result = verify_networking_token(_value(job, TokenValue).token, username)
        case SubmissionType.JOURNAL_API_VERIFIER:
            target = _owned(repository).target
            result = await verify_ci_status(target.owner, target.repo, github)
        case SubmissionType.DEPLOYED_API:
            result = await validate_deployed_api(_value(job, DeployedUrlValue).url)
        case SubmissionType.DEVOPS_VERIFICATION:
            target = _owned(repository).target
            result = await verify_devops_pipeline(target.owner, target.repo, github)
        case SubmissionType.SECURITY_SCANNING:
            target = _owned(repository).target
            result = await verify_security_scanning(target, github)
        case SubmissionType.CAREER_REFLECTION:
            return ValidationResult(
                is_valid=False,
                verification_completed=False,
                message=(
                    "Career reflection verification has been retired. "
                    "Use the Phase 7 self-review instead."
                ),
            )
        case _:
            assert_never(submission_type)
    return result


async def _run_check(
    job: PreparedVerificationAttempt,
    repository: OwnedRepository | None,
    github: GitHub,
) -> ValidationResult:
    with _tracer.start_as_current_span(
        "verification.step",
        attributes={"verification.check.name": job.requirement.submission_type.value},
    ) as span:
        result = await _dispatch(job, repository, github)
        result_state = _result_state(result)
        span.set_attribute("verification.step.result", result_state)
        if result_state == "unavailable":
            span.set_status(Status(StatusCode.ERROR))
        return result


async def run_verification(
    job: PreparedVerificationAttempt,
    *,
    github: GitHub | None = None,
) -> VerificationRunResult:
    """Check repository ownership, then run the submission type's check."""
    if (
        job.requirement.submission_type not in _USERNAME_OPTIONAL
        and not job.github_username
    ):
        return VerificationRunResult(
            attempt=job,
            validation_result=ValidationResult(
                is_valid=False,
                message="GitHub username is required for this verification",
                username_match=False,
            ),
        )

    github = github or GitHubClient()
    repository: OwnedRepository | None = None
    target = job.target
    if target is not None:
        with _tracer.start_as_current_span(
            "verification.step",
            attributes={"verification.check.name": "github_repository_ownership"},
        ) as span:
            ownership = await check_repository_ownership(target, job.user_id, github)
            if isinstance(ownership, ValidationResult):
                span.set_attribute(
                    "verification.step.result",
                    "failed" if ownership.verification_completed else "unavailable",
                )
                if not ownership.verification_completed:
                    span.set_status(Status(StatusCode.ERROR))
                return VerificationRunResult(
                    attempt=job,
                    validation_result=ownership,
                )
            span.set_attribute("verification.step.result", "passed")
            repository = ownership

    return VerificationRunResult(
        attempt=job,
        validation_result=await _run_check(job, repository, github),
    )
