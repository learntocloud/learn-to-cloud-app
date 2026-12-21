"""View data for the dedicated verification workspace."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from learn_to_cloud.models import SubmissionType
from learn_to_cloud.rendering.feedback import (
    FeedbackTaskContext,
    feedback_tasks_and_passed,
    incomplete_verification_message,
)
from learn_to_cloud.rendering.requirement_cards import (
    RequirementCardContext,
    build_checking_requirement_card_context,
    build_requirement_card_context,
)
from learn_to_cloud.repositories.verification_attempt_repository import (
    VerificationAttemptRepository,
)
from learn_to_cloud.schemas.curriculum import Phase
from learn_to_cloud.schemas.progress import PhaseProgress, VerificationProgress
from learn_to_cloud.schemas.requirements import HandsOnRequirement
from learn_to_cloud.services.progress_service import fetch_phase_progress
from learn_to_cloud.services.requirements import is_phase_verification_locked
from learn_to_cloud.services.submissions_service import (
    feedback_context_from_json,
    get_phase_submission_context,
)
from learn_to_cloud.services.verification_attempt_service import (
    INITIAL_VERIFICATION_STATUS_DELAY_SECONDS,
)

VERIFICATION_HISTORY_PAGE_SIZE = 10

_HISTORY_STATUS = {
    "succeeded": ("Verified", "success"),
    "failed": ("Needs work", "error"),
    "server_error": ("Verification incomplete", "warning"),
    "cancelled": ("Cancelled", "warning"),
}


@dataclass(frozen=True, slots=True)
class VerificationAttemptHistoryItem:
    """One terminal attempt rendered without its submitted value."""

    id: UUID
    requirement: HandsOnRequirement
    outcome: str
    validation_message: str | None
    feedback_tasks: list[FeedbackTaskContext]
    feedback_passed: int
    completed_at: datetime | None
    error_code: str | None = None

    @property
    def status_label(self) -> str:
        return _HISTORY_STATUS.get(self.outcome, ("Completed", "info"))[0]

    @property
    def status_variant(self) -> str:
        return _HISTORY_STATUS.get(self.outcome, ("Completed", "info"))[1]

    @property
    def display_message(self) -> str | None:
        if self.outcome == "server_error":
            return incomplete_verification_message(
                self.validation_message, self.error_code
            )
        return self.validation_message


@dataclass(frozen=True, slots=True)
class VerificationHistoryPage:
    """A bounded page of terminal attempts."""

    items: list[VerificationAttemptHistoryItem]
    page: int
    has_previous: bool
    has_next: bool


@dataclass(frozen=True, slots=True)
class PhaseVerificationWorkspace:
    """All state needed to render one phase's verification workflow."""

    phase: Phase
    phase_progress: PhaseProgress
    requirements: list[HandsOnRequirement]
    card_contexts_by_req: dict[str, RequirementCardContext]
    verification_locked: bool
    prerequisite_phase_id: int | None
    history: VerificationHistoryPage


def build_anonymous_verification_workspace(
    phase: Phase,
) -> PhaseVerificationWorkspace:
    """Read-only workspace for visitors who are not signed in.

    Shows the phase's requirements without personal progress, cards, or
    history; submitting still requires signing in.
    """
    requirements = (
        list(phase.hands_on_verification.requirements)
        if phase.hands_on_verification
        else []
    )
    return PhaseVerificationWorkspace(
        phase=phase,
        phase_progress=PhaseProgress(
            verification=VerificationProgress(
                requirements_verified=0,
                requirements_required=len(requirements),
            )
        ),
        requirements=requirements,
        card_contexts_by_req={},
        verification_locked=False,
        prerequisite_phase_id=None,
        history=VerificationHistoryPage(
            items=[], page=1, has_previous=False, has_next=False
        ),
    )


async def get_phase_verification_workspace(
    db: AsyncSession,
    user_id: int,
    phase: Phase,
    github_username: str,
    *,
    history_page: int = 1,
) -> PhaseVerificationWorkspace:
    """Build cards, polling state, progress, and gating for one phase."""
    if history_page < 1:
        raise ValueError("history_page must be at least 1")

    phase_progress = await fetch_phase_progress(db, user_id, phase)
    requirements = (
        list(phase.hands_on_verification.requirements)
        if phase.hands_on_verification
        else []
    )

    submission_context = await get_phase_submission_context(db, user_id, phase)
    requirements_by_uuid = {
        requirement.uuid: requirement for requirement in requirements
    }
    attempt_repository = VerificationAttemptRepository(db)
    active_attempts = await attempt_repository.get_active_for_requirements(
        user_id, requirements_by_uuid
    )
    active_attempts_by_slug = {
        requirements_by_uuid[attempt.requirement_uuid].slug: attempt
        for attempt in active_attempts
        if attempt.requirement_uuid in requirements_by_uuid
    }

    card_contexts_by_req: dict[str, RequirementCardContext] = {}
    for requirement in requirements:
        active_attempt = active_attempts_by_slug.get(requirement.slug)
        if active_attempt is not None:
            card_contexts_by_req[requirement.slug] = (
                build_checking_requirement_card_context(
                    requirement=requirement,
                    verification_attempt_id=active_attempt.id,
                    verification_status_delay_seconds=(
                        INITIAL_VERIFICATION_STATUS_DELAY_SECONDS
                    ),
                )
            )
        else:
            feedback_tasks, feedback_passed = feedback_tasks_and_passed(
                submission_context.feedback_by_req.get(requirement.slug)
            )
            card_contexts_by_req[requirement.slug] = build_requirement_card_context(
                requirement=requirement,
                github_username=github_username,
                submission=submission_context.submissions_by_req.get(requirement.slug),
                feedback_tasks=feedback_tasks,
                feedback_passed=feedback_passed,
            )

    history_rows = await attempt_repository.list_terminal_history_for_requirements(
        user_id,
        requirements_by_uuid,
        limit=VERIFICATION_HISTORY_PAGE_SIZE + 1,
        offset=(history_page - 1) * VERIFICATION_HISTORY_PAGE_SIZE,
    )
    history_items: list[VerificationAttemptHistoryItem] = []
    for attempt in history_rows[:VERIFICATION_HISTORY_PAGE_SIZE]:
        requirement = requirements_by_uuid.get(attempt.requirement_uuid)
        if requirement is None:
            continue

        feedback_tasks: list[FeedbackTaskContext] = []
        feedback_passed = 0
        if (
            requirement.submission_type != SubmissionType.CAREER_REFLECTION
            and attempt.outcome != "server_error"
        ):
            feedback_context = feedback_context_from_json(attempt.feedback_json)
            feedback_tasks, feedback_passed = feedback_tasks_and_passed(
                feedback_context
            )
        history_items.append(
            VerificationAttemptHistoryItem(
                id=attempt.id,
                requirement=requirement,
                outcome=attempt.outcome,
                validation_message=attempt.validation_message,
                feedback_tasks=feedback_tasks,
                feedback_passed=feedback_passed,
                completed_at=attempt.completed_at,
                error_code=attempt.error_code,
            )
        )

    verification_locked, prerequisite_phase_id = await is_phase_verification_locked(
        db, user_id, phase.order
    )
    return PhaseVerificationWorkspace(
        phase=phase,
        phase_progress=phase_progress,
        requirements=requirements,
        card_contexts_by_req=card_contexts_by_req,
        verification_locked=verification_locked,
        prerequisite_phase_id=prerequisite_phase_id,
        history=VerificationHistoryPage(
            items=history_items,
            page=history_page,
            has_previous=history_page > 1,
            has_next=len(history_rows) > VERIFICATION_HISTORY_PAGE_SIZE,
        ),
    )
