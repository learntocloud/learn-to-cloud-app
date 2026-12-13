"""HTML response builders shared by HTMX route handlers."""

from __future__ import annotations

from uuid import UUID

from fastapi import Request
from fastapi.responses import HTMLResponse

from learn_to_cloud.core.auth import AuthenticatedUser
from learn_to_cloud.rendering.requirement_cards import (
    RequirementCardContext,
    build_checking_requirement_card_context,
    build_input_error_requirement_card_context,
    build_unavailable_requirement_card_context,
)
from learn_to_cloud.rendering.templates import templates
from learn_to_cloud.schemas.requirements import HandsOnRequirement


def reload_page_response() -> HTMLResponse:
    return HTMLResponse(
        "<div hx-trigger='load' "
        "hx-on::load='setTimeout(()=>location.reload(),100)'></div>"
    )


def status_error_response(
    message: str,
    *,
    status_code: int = 400,
) -> HTMLResponse:
    return HTMLResponse(
        f"<div class='text-red-600 text-sm p-2'>{message}</div>",
        status_code=status_code,
    )


def render_requirement_card(
    request: Request,
    card: RequirementCardContext,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "partials/requirement_card.html",
        {"card": card},
    )


def render_input_error(
    request: Request,
    current_user: AuthenticatedUser,
    requirement: HandsOnRequirement,
    message: str,
) -> HTMLResponse:
    return render_requirement_card(
        request,
        build_input_error_requirement_card_context(
            requirement=requirement,
            github_username=current_user.github_username,
            message=message,
        ),
    )


def render_processing(
    request: Request,
    requirement: HandsOnRequirement,
    attempt_id: UUID,
    *,
    delay_seconds: int,
) -> HTMLResponse:
    return render_requirement_card(
        request,
        build_checking_requirement_card_context(
            requirement=requirement,
            verification_attempt_id=attempt_id,
            verification_status_delay_seconds=delay_seconds,
        ),
    )


def render_unavailable(
    request: Request,
    current_user: AuthenticatedUser,
    requirement: HandsOnRequirement,
    message: str,
) -> HTMLResponse:
    return render_requirement_card(
        request,
        build_unavailable_requirement_card_context(
            requirement=requirement,
            github_username=current_user.github_username,
            message=message,
        ),
    )
