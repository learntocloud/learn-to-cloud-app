"""Page routes — server-side rendered HTML pages.

These routes serve full Jinja2 pages. They call the same services as the
JSON API routes but render HTML templates instead of returning JSON.
"""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from learn_to_cloud.core.database import DbSession
from learn_to_cloud.core.routing import LoginRedirectRoute
from learn_to_cloud.curriculum.legacy_urls import (
    is_retired_module_slug,
    replacement_lesson_slug,
)
from learn_to_cloud.curriculum.prompts import lesson_study_prompt, study_prompt_anchor
from learn_to_cloud.curriculum.reads import (
    find_lesson_index,
    get_curriculum_overview,
    get_lesson_study_prompts,
    get_next_phase,
    get_phase_by_slug,
)
from learn_to_cloud.models import User
from learn_to_cloud.rendering.copilot_app import copilot_app_session_url
from learn_to_cloud.rendering.lesson_navigation import build_next_link, build_prev_link
from learn_to_cloud.rendering.markdown import render_lesson_md
from learn_to_cloud.rendering.page_content import FAQS
from learn_to_cloud.rendering.templates import templates
from learn_to_cloud.schemas.curriculum import Phase
from learn_to_cloud.services.community_service import get_community_page_data
from learn_to_cloud.services.dashboard_service import get_dashboard_data
from learn_to_cloud.services.progress_service import fetch_phase_progress
from learn_to_cloud.services.requirements import is_phase_verification_locked
from learn_to_cloud.services.sessions_service import (
    CurrentAccount,
    OptionalCurrentAccount,
)
from learn_to_cloud.services.transition_telemetry import (
    build_phase_transition_id,
    is_valid_phase_transition_id,
)
from learn_to_cloud.services.verification_page_service import (
    build_anonymous_verification_workspace,
    get_phase_verification_workspace,
)

router = APIRouter(
    tags=["pages"], include_in_schema=False, route_class=LoginRedirectRoute
)


def _template_context(user: User | None = None, **kwargs: object) -> dict:
    """Build common template context."""
    return {
        "user": user,
        "now": datetime.now(UTC),
        **kwargs,
    }


def _has_verification(phase: Phase) -> bool:
    return bool(
        phase.hands_on_verification and phase.hands_on_verification.requirements
    )


def _next_phase_link(
    account: User, phase: Phase
) -> tuple[Phase | None, str | None, str | None]:
    """Return the next phase, its tracked start URL, and the transition id."""
    next_phase = get_next_phase(phase.order)
    if next_phase is None:
        return None, None, None
    transition_id = build_phase_transition_id(
        account.id, source_phase=phase.order, target_phase=next_phase.order
    )
    url = (
        f"/phase/{next_phase.order}?from_phase={phase.order}&transition={transition_id}"
    )
    return next_phase, url, transition_id


def _started_transition_id(request: Request, account: User, phase: Phase) -> str | None:
    """Return the transition id when a learner arrives from the previous phase."""
    source_value = request.query_params.get("from_phase")
    transition_id = request.query_params.get("transition")
    if not transition_id or not source_value:
        return None
    try:
        source_phase = int(source_value)
    except ValueError:
        return None
    previous_next_phase = get_next_phase(source_phase)
    if (
        previous_next_phase is not None
        and previous_next_phase.order == phase.order
        and is_valid_phase_transition_id(
            transition_id,
            account.id,
            source_phase=source_phase,
            target_phase=phase.order,
        )
    ):
        return transition_id
    return None


async def _learner_phase_context(
    request: Request, db: DbSession, account: User, phase: Phase
) -> dict[str, object]:
    """Signed-in learner's progress, verification lock, and phase transitions."""
    detail = await fetch_phase_progress(db, account.id, phase)
    verification_locked, prerequisite_phase_id = False, None
    if _has_verification(phase) and not detail.verification.is_complete:
        (
            verification_locked,
            prerequisite_phase_id,
        ) = await is_phase_verification_locked(db, account.id, phase.order)
    next_phase, next_phase_start_url, phase_transition_id = _next_phase_link(
        account, phase
    )
    started_transition_id = _started_transition_id(request, account, phase)
    return {
        "phase_progress": detail,
        "verification_locked": verification_locked,
        "prerequisite_phase_id": prerequisite_phase_id,
        "next_phase": next_phase,
        "next_phase_start_url": next_phase_start_url,
        "phase_transition_id": phase_transition_id,
        "phase_started_transition_id": started_transition_id,
        "source_phase": request.query_params.get("from_phase")
        if started_transition_id
        else None,
    }


@router.get("/", response_class=HTMLResponse, summary="Home page")
async def home_page(
    request: Request,
    db: DbSession,
    account: OptionalCurrentAccount,
) -> HTMLResponse:
    """Home page with the curriculum index and, when signed in, progress."""
    phases = get_curriculum_overview()
    dashboard = await get_dashboard_data(db, account.id) if account else None

    return templates.TemplateResponse(
        request,
        "pages/home.html",
        _template_context(
            user=account,
            phases=phases,
            dashboard=dashboard,
        ),
    )


@router.get("/curriculum", include_in_schema=False)
async def curriculum_page() -> RedirectResponse:
    """Redirect the retired curriculum page to its home page section."""
    return RedirectResponse(url="/#curriculum", status_code=301)


@router.get(
    "/phase/{phase_id:int}",
    response_class=HTMLResponse,
    summary="Phase detail",
)
async def phase_page(
    request: Request,
    phase_id: int,
    db: DbSession,
    account: OptionalCurrentAccount,
) -> HTMLResponse:
    """Single phase learning detail, with progress when signed in."""
    phase = get_phase_by_slug(f"phase{phase_id}")
    if phase is None:
        return templates.TemplateResponse(
            request,
            "pages/404.html",
            _template_context(user=account),
            status_code=404,
        )

    learner = (
        await _learner_phase_context(request, db, account, phase) if account else {}
    )
    return templates.TemplateResponse(
        request,
        "pages/phase.html",
        _template_context(
            user=account,
            phase=phase,
            has_verification=_has_verification(phase),
            **learner,
        ),
    )


@router.get("/verifications", include_in_schema=False)
async def verifications_page() -> RedirectResponse:
    """Redirect the retired verifications hub to the home index."""
    return RedirectResponse(url="/#curriculum", status_code=301)


@router.get(
    "/phase/{phase_id:int}/verification",
    response_class=HTMLResponse,
    summary="Phase verification",
)
async def phase_verification_page(
    request: Request,
    phase_id: int,
    db: DbSession,
    account: OptionalCurrentAccount,
    history_page: Annotated[int, Query(ge=1)] = 1,
) -> HTMLResponse:
    """One phase's verification requirements; submitting requires auth."""
    phase = get_phase_by_slug(f"phase{phase_id}")
    if phase is None:
        return templates.TemplateResponse(
            request,
            "pages/404.html",
            _template_context(user=account),
            status_code=404,
        )

    if account is None:
        workspace = build_anonymous_verification_workspace(phase)
    else:
        workspace = await get_phase_verification_workspace(
            db,
            account.id,
            phase,
            account.github_username,
            history_page=history_page,
        )
    next_phase = get_next_phase(phase.order)
    next_phase_start_url = phase_transition_id = None
    if account is not None and next_phase is not None:
        _, next_phase_start_url, phase_transition_id = _next_phase_link(account, phase)
    return templates.TemplateResponse(
        request,
        "pages/verification_phase.html",
        _template_context(
            user=account,
            phase=workspace.phase,
            phase_progress=workspace.phase_progress,
            requirements=workspace.requirements,
            card_contexts_by_req=workspace.card_contexts_by_req,
            verification_locked=workspace.verification_locked,
            prerequisite_phase_id=workspace.prerequisite_phase_id,
            history=workspace.history,
            lesson_number=len(phase.lessons) + 1,
            total_lessons=len(phase.lessons) + 1,
            next_phase=next_phase,
            next_phase_start_url=next_phase_start_url,
            phase_transition_id=phase_transition_id,
        ),
    )


@router.get(
    "/phase/{phase_id:int}/{module_slug}/{lesson_slug}",
    include_in_schema=False,
)
async def legacy_lesson_redirect(
    request: Request, phase_id: int, module_slug: str, lesson_slug: str
) -> Response:
    """Redirect module-scoped lesson URLs to the lesson or its phase."""
    phase = get_phase_by_slug(f"phase{phase_id}")
    if phase is None or not is_retired_module_slug(phase_id, module_slug):
        return templates.TemplateResponse(
            request, "pages/404.html", _template_context(), status_code=404
        )
    lesson_slug = replacement_lesson_slug(phase_id, lesson_slug) or lesson_slug
    if find_lesson_index(phase, lesson_slug) is not None:
        return RedirectResponse(url=f"/phase/{phase_id}/{lesson_slug}", status_code=301)
    return RedirectResponse(url=f"/phase/{phase_id}", status_code=301)


@router.get(
    "/phase/{phase_id:int}/{slug}",
    response_class=HTMLResponse,
    summary="Lesson",
)
async def lesson_page(
    request: Request,
    phase_id: int,
    slug: str,
    account: OptionalCurrentAccount,
) -> Response:
    """One in-app lesson page; retired module and lesson URLs redirect."""
    phase = get_phase_by_slug(f"phase{phase_id}")
    index = find_lesson_index(phase, slug) if phase is not None else None
    if phase is None or index is None:
        if phase is not None and is_retired_module_slug(phase_id, slug):
            return RedirectResponse(url=f"/phase/{phase_id}", status_code=301)
        replacement = replacement_lesson_slug(phase_id, slug)
        if phase is not None and replacement is not None:
            return RedirectResponse(
                url=f"/phase/{phase_id}/{replacement}", status_code=301
            )
        return templates.TemplateResponse(
            request,
            "pages/404.html",
            _template_context(user=account),
            status_code=404,
        )

    has_verification = _has_verification(phase)
    lesson = phase.lessons[index]
    lesson_html, lesson_toc = render_lesson_md(lesson.markdown)
    study_url = study_copy_url = None
    if lesson.study_prompt and lesson.slug:
        lesson_url = request.url_for("lesson_page", phase_id=phase_id, slug=lesson.slug)
        study_url = copilot_app_session_url(
            lesson_study_prompt(lesson.study_prompt, str(lesson_url))
        )
        study_copy_url = f"/prompts#{study_prompt_anchor(phase.order, lesson.slug)}"
    return templates.TemplateResponse(
        request,
        "pages/lesson.html",
        _template_context(
            user=account,
            phase=phase,
            lesson=lesson,
            lesson_html=lesson_html,
            lesson_toc=lesson_toc,
            lesson_number=index + 1,
            total_lessons=len(phase.lessons) + (1 if has_verification else 0),
            phase_id=phase_id,
            study_url=study_url,
            study_copy_url=study_copy_url,
            prev_link=build_prev_link(phase, index),
            next_link=build_next_link(
                phase,
                index,
                has_verification=has_verification,
                is_last_phase=get_next_phase(phase.order) is None,
            ),
        ),
    )


@router.get("/dashboard", include_in_schema=False)
async def dashboard_page() -> RedirectResponse:
    """Redirect the retired dashboard to the home index."""
    return RedirectResponse(url="/", status_code=301)


@router.get("/account", response_class=HTMLResponse, summary="Account settings")
async def account_page(
    request: Request,
    account: CurrentAccount,
) -> HTMLResponse:
    """Account settings page."""
    return templates.TemplateResponse(
        request,
        "pages/account.html",
        _template_context(user=account),
    )


@router.get("/analytics", response_class=HTMLResponse, summary="Analytics")
async def analytics_page(
    request: Request,
    db: DbSession,
    account: OptionalCurrentAccount,
) -> HTMLResponse:
    """Public learner progress, phase activity, and graduates."""
    community = await get_community_page_data(db)

    return templates.TemplateResponse(
        request,
        "pages/analytics.html",
        _template_context(
            user=account,
            community=community,
        ),
    )


@router.get("/community", include_in_schema=False)
@router.get("/stats", include_in_schema=False)
async def analytics_page_redirect() -> RedirectResponse:
    """Redirect former analytics URLs."""
    return RedirectResponse(url="/analytics", status_code=308)


@router.get("/faq", response_class=HTMLResponse, summary="FAQ")
async def faq_page(
    request: Request,
    account: OptionalCurrentAccount,
) -> HTMLResponse:
    """FAQ page."""
    return templates.TemplateResponse(
        request,
        "pages/faq.html",
        _template_context(user=account, faqs=FAQS),
    )


@router.get("/prompts", response_class=HTMLResponse, summary="AI prompts")
async def prompts_page(
    request: Request,
    account: OptionalCurrentAccount,
) -> HTMLResponse:
    """Show the curriculum's copyable AI prompts."""
    return templates.TemplateResponse(
        request,
        "pages/prompts.html",
        _template_context(
            user=account,
            study_groups=get_lesson_study_prompts(str(request.base_url)),
        ),
    )


@router.get("/privacy", response_class=HTMLResponse, summary="Privacy policy")
async def privacy_page(
    request: Request,
    account: OptionalCurrentAccount,
) -> HTMLResponse:
    """Privacy policy page."""
    return templates.TemplateResponse(
        request,
        "pages/privacy.html",
        _template_context(user=account),
    )


@router.get("/terms", response_class=HTMLResponse, summary="Terms of service")
async def terms_page(
    request: Request,
    account: OptionalCurrentAccount,
) -> HTMLResponse:
    """Terms of service page."""
    return templates.TemplateResponse(
        request,
        "pages/terms.html",
        _template_context(user=account),
    )


@router.get("/done", response_class=HTMLResponse, summary="Curriculum finished")
async def done_page(
    request: Request,
    account: OptionalCurrentAccount,
) -> HTMLResponse:
    """End-of-curriculum page."""
    return templates.TemplateResponse(
        request,
        "pages/done.html",
        _template_context(user=account),
    )
