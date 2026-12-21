"""Smoke tests — verify every page template renders without crashing.

These tests use httpx2.AsyncClient against the real FastAPI app with real
Jinja2 templates.  They mock DB-dependent services and auth but exercise
the full ASGI stack: middleware → route → template → response.

What they catch:
- Jinja2 UndefinedError (template uses a variable the route didn't pass)
- TemplateSyntaxError (broken template syntax)
- Missing template files
- Middleware ordering issues

What they DON'T test:
- HTML correctness or content
- Database queries
- Business logic (covered by unit tests)

Marked @pytest.mark.smoke so they can be run separately:
    uv run pytest -m smoke
"""

import re
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
import pytest_asyncio
from fastapi.responses import HTMLResponse
from httpx2 import ASGITransport, AsyncClient

from learn_to_cloud.core.database import get_db
from learn_to_cloud.curriculum.reads import (
    get_curriculum_catalog,
    get_lesson_study_prompts,
)
from learn_to_cloud.curriculum.yaml_loader import (
    get_all_phases_from_yaml,
)
from learn_to_cloud.main import app
from learn_to_cloud.rendering.feedback import feedback_tasks_and_passed
from learn_to_cloud.rendering.requirement_cards import (
    build_requirement_card_context,
)
from learn_to_cloud.schemas.curriculum import LessonOverview, PhaseOverview
from learn_to_cloud.schemas.progress import (
    DashboardData,
    PhaseProgress,
    PhaseSummaryData,
    VerificationProgress,
)
from learn_to_cloud.schemas.verification import SubmissionData
from learn_to_cloud.services.sessions_service import optional_authenticated_account
from tests.support.requirement_factories import (
    career_reflection_requirement,
    ctf_token_requirement,
    profile_readme_requirement,
)

# =============================================================================
# Fixtures
# =============================================================================


def _fake_user() -> MagicMock:
    """Minimal user object that satisfies template rendering."""
    user = MagicMock()
    user.id = 1
    user.display_name = "Test User"
    user.github_username = "testuser"
    user.avatar_url = "https://example.com/avatar.png"
    user.is_admin = False
    user.created_at = datetime(2024, 1, 1, tzinfo=UTC)
    return user


def _fake_dashboard() -> DashboardData:
    """Minimal dashboard data for template rendering."""
    return DashboardData(
        phases=[
            PhaseSummaryData(
                order=1,
                name="Phase 1",
                progress=PhaseProgress(
                    verification=VerificationProgress(
                        requirements_verified=0, requirements_required=2
                    ),
                ),
            ),
        ],
        phases_completed=0,
        total_phases=7,
        is_program_complete=False,
        continue_phase=None,
    )


@pytest.fixture
def _patched_content():
    """Route smoke tests don't run against a real DB; redirect content reads
    to the authored YAML loader so routes get a real curriculum tree."""

    yaml_phases = get_all_phases_from_yaml()
    yaml_overview = tuple(
        PhaseOverview(
            order=phase.order,
            name=phase.name,
            slug=phase.slug,
            description=phase.description,
            short_description=phase.short_description,
            lessons=[
                LessonOverview(title=lesson.title, slug=lesson.slug)
                for lesson in phase.lessons
            ],
        )
        for phase in yaml_phases
    )

    def _phase_by_slug(slug):
        return next((p for p in yaml_phases if p.slug == slug), None)

    with (
        patch(
            "learn_to_cloud.routes.pages_routes.get_curriculum_overview",
            return_value=yaml_overview,
        ),
        patch(
            "learn_to_cloud.routes.pages_routes.get_phase_by_slug",
            side_effect=_phase_by_slug,
        ),
    ):
        yield


@pytest_asyncio.fixture
async def anon_client(_patched_content):
    """HTTP client for anonymous (unauthenticated) requests.

    Mocks DB dependencies and auth to return None (anonymous user).
    Does NOT require a running database.
    """

    mock_db = AsyncMock()

    def _override_get_db():
        return mock_db

    def _override_optional_user():
        return None

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[optional_authenticated_account] = _override_optional_user

    # Mark app as initialized so /ready doesn't 503
    app.state.init_done = True
    app.state.init_error = None
    app.state.engine = MagicMock()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_client(_patched_content):
    """HTTP client for authenticated requests.

    Overrides the account resolver and mocks route database work.
    """

    mock_db = AsyncMock()

    def _override_get_db():
        return mock_db

    def _override_current_user():
        return _fake_user()

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[optional_authenticated_account] = _override_current_user

    app.state.init_done = True
    app.state.init_error = None
    app.state.engine = MagicMock()
    app.state.session_maker = MagicMock()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


# =============================================================================
# Public pages (anonymous)
# =============================================================================


@pytest.mark.smoke
class TestPublicPageSmoke:
    """Verify public page templates render without errors."""

    async def test_home_page_renders(self, anon_client: AsyncClient):
        """GET / renders the home page template."""
        response = await anon_client.get("/")
        assert response.status_code == 200

    async def test_home_page_includes_curriculum(self, anon_client: AsyncClient):
        """GET / renders the curriculum section."""
        response = await anon_client.get("/")
        assert 'id="curriculum"' in response.text
        assert 'href="/phase/1/practice-git-fundamentals"' in response.text

    @pytest.mark.parametrize(
        ("path", "location"),
        [
            ("/curriculum", "/#curriculum"),
            ("/verifications", "/#curriculum"),
            ("/dashboard", "/"),
        ],
    )
    async def test_retired_pages_redirect_home(
        self, anon_client: AsyncClient, path: str, location: str
    ):
        response = await anon_client.get(path, follow_redirects=False)
        assert response.status_code == 301
        assert response.headers["location"] == location

    @pytest.mark.parametrize(
        "path", ["/faq", "/prompts", "/privacy", "/terms", "/done"]
    )
    async def test_public_page_renders(self, anon_client: AsyncClient, path: str):
        response = await anon_client.get(path)
        assert response.status_code == 200

    async def test_prompts_page_lists_every_lesson_study_prompt(
        self, anon_client: AsyncClient
    ):
        response = await anon_client.get("/prompts")
        assert response.status_code == 200
        assert "Do not improve my summary" in response.text
        prompts = [
            prompt
            for group in get_lesson_study_prompts("http://test/")
            for prompt in group.prompts
        ]
        assert len(prompts) > 100
        assert response.text.count('x-ref="code"') == len(prompts) + 2
        for prompt in prompts:
            assert f'id="{prompt.anchor}"' in response.text
            lesson = await anon_client.get(prompt.lesson_url)
            assert lesson.status_code == 200, prompt.lesson_url

    async def test_404_page_renders(self, anon_client: AsyncClient):
        """Unknown URL renders the 404 template (not a JSON error)."""
        response = await anon_client.get("/this-does-not-exist")
        assert response.status_code == 404


# =============================================================================
# Auth-required pages
# =============================================================================


@pytest.mark.smoke
class TestAuthPageSmoke:
    """Verify authenticated page templates render without errors."""

    async def test_home_renders_progress_for_signed_in_learner(
        self, auth_client: AsyncClient
    ):
        """GET / shows the curriculum index with the learner's progress."""
        with (
            patch(
                "learn_to_cloud.routes.pages_routes.get_dashboard_data",
                return_value=_fake_dashboard(),
            ),
        ):
            response = await auth_client.get("/")
        assert response.status_code == 200
        assert "Start:" in response.text

    async def test_account_renders(self, auth_client: AsyncClient):
        """GET /account renders the account settings template."""
        response = await auth_client.get("/account")
        assert response.status_code == 200

    async def test_typed_verification_submission_routes_bind_forms(
        self, auth_client: AsyncClient
    ):

        requirements = {
            "profile-readme": profile_readme_requirement(slug="profile-readme"),
            "linux-token": ctf_token_requirement(
                slug="linux-token",
                min_length=200,
            ),
            "career-reflection": career_reflection_requirement(
                slug="career-reflection",
                min_answer_length=3,
                question_count=2,
            ),
        }

        with (
            patch(
                "learn_to_cloud.routes.htmx_routes.get_requirement_by_slug",
                side_effect=requirements.get,
            ),
            patch(
                "learn_to_cloud.routes.htmx_routes._submit_canonical_verification",
                new_callable=AsyncMock,
                return_value=HTMLResponse("processing"),
            ) as mock_submit,
        ):
            derived = await auth_client.post(
                "/htmx/verifications/profile-readme/submit/derived"
            )
            value = await auth_client.post(
                "/htmx/verifications/linux-token/submit/value",
                data={"submitted_value": "t" * 200},
            )
            reflection = await auth_client.post(
                "/htmx/verifications/career-reflection/submit/reflection",
                content="answers=first+answer&answers=second+answer",
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )

        assert derived.status_code == 200
        assert value.status_code == 200
        assert reflection.status_code == 200
        assert mock_submit.await_count == 3

    async def test_phase_page_renders(self, auth_client: AsyncClient):
        """GET /phase/1 renders the phase detail template."""

        phases = get_all_phases_from_yaml()
        if not phases:
            pytest.skip("No content phases loaded")

        detail = PhaseProgress(
            verification=VerificationProgress(
                requirements_verified=0, requirements_required=0
            ),
        )

        with (
            patch(
                "learn_to_cloud.routes.pages_routes.fetch_phase_progress",
                return_value=detail,
            ),
        ):
            response = await auth_client.get("/phase/1")
        assert response.status_code == 200

    async def test_phase7_renders_self_review_without_verification(
        self, auth_client: AsyncClient
    ):
        """Phase 7 omits in-app verification and serves the self-review lesson."""
        detail = PhaseProgress(
            verification=VerificationProgress(
                requirements_verified=0, requirements_required=0
            ),
        )
        with patch(
            "learn_to_cloud.routes.pages_routes.fetch_phase_progress",
            return_value=detail,
        ):
            phase_response = await auth_client.get("/phase/7")
        assert phase_response.status_code == 200
        assert 'id="verification-section"' not in phase_response.text
        assert 'href="/phase/7/review-your-readiness"' in phase_response.text

        lesson_response = await auth_client.get("/phase/7/review-your-readiness")
        assert lesson_response.status_code == 200
        assert "<pre><code" in lesson_response.text
        assert "/phase/7/verification" not in lesson_response.text

    async def test_phase_verification_page_shows_feedback(
        self, auth_client: AsyncClient
    ):
        """A passed requirement still surfaces its rubric feedback (the why)."""

        phase = next(
            (p for p in get_all_phases_from_yaml() if p.slug == "phase1"), None
        )
        if not phase or not phase.hands_on_verification:
            pytest.skip("No hands-on requirements in phase1")
        req_slug = phase.hands_on_verification.requirements[0].slug

        verified_submission = SubmissionData(
            submitted_value="https://github.com/testuser/repo",
            is_validated=True,
            validated_at=datetime(2024, 1, 2, tzinfo=UTC),
            verification_completed=True,
        )
        requirement = phase.hands_on_verification.requirements[0]
        feedback_tasks, feedback_passed = feedback_tasks_and_passed(
            {
                "tasks": [
                    {
                        "name": "Reflection depth",
                        "passed": True,
                        "message": "You clearly explained what you explored.",
                        "next_steps": "",
                    }
                ],
                "passed": 1,
            }
        )

        detail = PhaseProgress(
            verification=VerificationProgress(
                requirements_verified=1, requirements_required=1
            ),
        )
        workspace = SimpleNamespace(
            phase=phase,
            phase_progress=detail,
            requirements=[requirement],
            card_contexts_by_req={
                req_slug: build_requirement_card_context(
                    requirement=requirement,
                    github_username="testuser",
                    submission=verified_submission,
                    feedback_tasks=feedback_tasks,
                    feedback_passed=feedback_passed,
                )
            },
            verification_locked=False,
            prerequisite_phase_id=None,
            history=SimpleNamespace(
                items=[],
                page=1,
                has_previous=False,
                has_next=False,
            ),
        )

        with (
            patch(
                "learn_to_cloud.routes.pages_routes.get_phase_verification_workspace",
                return_value=workspace,
            ),
        ):
            response = await auth_client.get("/phase/1/verification")

        assert response.status_code == 200
        assert "Review summary" in response.text
        assert "You clearly explained what you explored." in response.text

    async def test_retired_module_url_redirects_to_phase(
        self, auth_client: AsyncClient
    ):
        """GET /phase/1/{retired_module_slug} redirects to the phase page."""
        response = await auth_client.get(
            "/phase/1/developer-setup", follow_redirects=False
        )
        assert response.status_code == 301
        assert response.headers["location"] == "/phase/1"

    @pytest.mark.parametrize(
        ("path", "replacement"),
        [
            ("/phase/1/terraform-apply", "practice-terraform"),
            ("/phase/1/iac/terraform-apply", "practice-terraform"),
            ("/phase/1/set-up-github-copilot", "set-up-an-ai-assistant"),
        ],
    )
    async def test_retired_lesson_url_redirects_to_replacement(
        self, auth_client: AsyncClient, path: str, replacement: str
    ):
        """A merged or renamed lesson's old URL redirects to its replacement."""
        response = await auth_client.get(path, follow_redirects=False)
        assert response.status_code == 301
        assert response.headers["location"] == f"/phase/1/{replacement}"


# =============================================================================
# Redirect behavior
# =============================================================================


@pytest.mark.smoke
class TestRedirectSmoke:
    """Verify redirect routes work through the full ASGI stack."""

    @pytest.mark.parametrize(
        "path",
        ["/account"],
    )
    async def test_auth_required_redirects_to_login(
        self,
        anon_client: AsyncClient,
        path: str,
    ):
        """Authenticated pages redirect anonymous visitors to login."""
        response = await anon_client.get(path, follow_redirects=False)
        assert response.status_code == 303
        assert "/auth/login" in response.headers["location"]


@pytest.mark.smoke
async def test_lesson_page_links_to_next_lesson_without_completion(
    auth_client: AsyncClient,
):
    phase = get_curriculum_catalog().phases_by_slug["phase1"]
    index, lesson = next(
        (i, lesson)
        for i, lesson in enumerate(phase.lessons)
        if lesson.slug == "practice-git-fundamentals"
    )
    lesson_url = f"/phase/1/{lesson.slug}"

    page = await auth_client.get(lesson_url)
    assert page.status_code == 200
    assert "<pre><code" in page.text
    assert 'class="callout callout-note"' in page.text
    assert f"/phase/1#lesson-{index + 1}" in page.text
    following = phase.lessons[index + 1]
    if following.has_page:
        next_url = f"/phase/1/{following.slug}"
    else:
        next_url = f"/phase/1#lesson-{index + 2}"
    lesson_nav = page.text.split('aria-label="Lesson navigation"', 1)[1]
    lesson_nav = lesson_nav.split("</nav>", 1)[0]
    assert f'href="{next_url}"' in lesson_nav
    assert "hx-post" not in lesson_nav
    assert "Mark complete" not in page.text

    legacy = await auth_client.get(
        f"/phase/1/developer-setup/{lesson.slug}", follow_redirects=False
    )
    assert legacy.status_code == 301
    assert legacy.headers["location"] == lesson_url


@pytest.mark.smoke
async def test_guests_can_read_phases_and_lessons(anon_client: AsyncClient):
    phase = await anon_client.get("/phase/1")
    assert phase.status_code == 200
    assert 'href="/phase/1/verification"' in phase.text
    assert not re.search(r"\d+/\d+ verified", phase.text)

    lesson = await anon_client.get("/phase/1/practice-git-fundamentals")
    assert lesson.status_code == 200
    assert "<pre><code" in lesson.text


@pytest.mark.smoke
async def test_guests_can_read_verification_but_not_submit(anon_client: AsyncClient):
    response = await anon_client.get("/phase/1/verification")
    assert response.status_code == 200
    assert "Sign in with GitHub" in response.text
    assert "Fork the Linux CTFs Repository" in response.text
    assert "<form" not in response.text
    assert "Past attempts" not in response.text


@pytest.mark.smoke
async def test_lesson_page_rejects_unknown_lessons(auth_client: AsyncClient):
    assert (await auth_client.get(f"/lesson/{uuid4()}")).status_code == 404
    assert (await auth_client.get("/phase/1/not-a-lesson")).status_code == 404
    renamed = await auth_client.get(
        "/phase/1/developer-setup/not-a-lesson", follow_redirects=False
    )
    assert renamed.status_code == 301
    assert renamed.headers["location"] == "/phase/1"
    assert (
        await auth_client.get("/phase/1/not-a-module/practice-git-fundamentals")
    ).status_code == 404
