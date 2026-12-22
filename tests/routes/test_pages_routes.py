"""Unit tests for page-route contracts not covered by real-render smoke tests."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from learn_to_cloud.models import User
from learn_to_cloud.rendering.copilot_app import copilot_app_session_url
from learn_to_cloud.routes.pages_routes import (
    analytics_page,
    analytics_page_redirect,
    lesson_page,
    phase_page,
)
from learn_to_cloud.schemas.curriculum import Lesson
from learn_to_cloud.services.transition_telemetry import build_phase_transition_id


@pytest.fixture(autouse=True)
def _patch_templates():
    """Patch the templates module import for all page route tests."""
    mock_templates = MagicMock()
    with patch("learn_to_cloud.routes.pages_routes.templates", mock_templates):
        yield mock_templates


def _mock_request(mock_templates: MagicMock) -> tuple[MagicMock, MagicMock]:
    """Build mock Request. Returns (request, template_response_mock)."""
    request = MagicMock()
    mock_templates.TemplateResponse.reset_mock()
    return request, mock_templates.TemplateResponse


def _fake_phase(*, order: int = 1, name: str = "Phase 1", slug: str = "phase1"):
    """Build a minimal mock phase object."""
    phase = MagicMock()
    phase.order = order
    phase.name = name
    phase.slug = slug
    phase.lessons = []
    phase.hands_on_verification = None
    return phase


@pytest.mark.unit
class TestPhasePage:
    """Tests for GET /phase/{phase_id}."""

    async def test_phase_returns_404_for_unknown_phase(self, _patch_templates):
        """Non-existent phase renders 404 template."""
        request, template = _mock_request(_patch_templates)
        mock_db = AsyncMock()

        with (
            patch(
                "learn_to_cloud.routes.pages_routes.get_phase_by_slug",
                return_value=None,
            ),
        ):
            await phase_page(
                request,
                phase_id=999,
                db=mock_db,
                account=User(id=1, github_username="testuser"),
            )

        assert template.call_args[0][1] == "pages/404.html"
        # Verify 404 status code is set
        call_kwargs = template.call_args[1] if template.call_args[1] else {}
        assert call_kwargs.get("status_code") == 404

    @pytest.mark.parametrize("valid", [True, False])
    async def test_phase_page_records_next_phase_start(self, _patch_templates, valid):
        request, template = _mock_request(_patch_templates)
        account = User(id=1, github_username="testuser")
        transition = build_phase_transition_id(1, source_phase=1, target_phase=2)
        request.query_params = {
            "from_phase": "1",
            "transition": transition if valid else "forged",
        }

        with patch(
            "learn_to_cloud.routes.pages_routes.fetch_phase_progress",
            return_value=MagicMock(),
        ):
            await phase_page(request, phase_id=2, db=AsyncMock(), account=account)

        ctx = template.call_args[0][2]
        assert ctx["phase_started_transition_id"] == (transition if valid else None)

    @pytest.mark.parametrize(
        ("is_complete", "expected"),
        [(False, (True, 4)), (True, (False, None))],
    )
    async def test_phase_page_passes_verification_lock(
        self, _patch_templates, is_complete, expected
    ):
        request, template = _mock_request(_patch_templates)
        request.query_params = {}
        phase = _fake_phase(order=5, slug="phase5")
        phase.hands_on_verification = MagicMock(requirements=[MagicMock()])
        detail = MagicMock()
        detail.verification.is_complete = is_complete

        with (
            patch(
                "learn_to_cloud.routes.pages_routes.get_phase_by_slug",
                return_value=phase,
            ),
            patch(
                "learn_to_cloud.routes.pages_routes.fetch_phase_progress",
                return_value=detail,
            ),
            patch(
                "learn_to_cloud.routes.pages_routes.is_phase_verification_locked",
                return_value=(True, 4),
            ) as locked,
        ):
            await phase_page(
                request,
                phase_id=5,
                db=AsyncMock(),
                account=User(id=1, github_username="testuser"),
            )

        ctx = template.call_args[0][2]
        assert (ctx["verification_locked"], ctx["prerequisite_phase_id"]) == expected
        assert locked.await_count == (0 if is_complete else 1)


@pytest.mark.unit
class TestLessonPage:
    """Tests for GET /phase/{phase_id}/{slug}."""

    async def test_unknown_slug_returns_404(self, _patch_templates):
        request, template = _mock_request(_patch_templates)

        with patch(
            "learn_to_cloud.routes.pages_routes.get_phase_by_slug",
            return_value=_fake_phase(),
        ):
            await lesson_page(
                request,
                phase_id=1,
                slug="bad-slug",
                account=User(id=1, github_username="testuser"),
            )

        assert template.call_args[0][1] == "pages/404.html"

    async def test_study_url_links_prompt_to_absolute_lesson_url(
        self, _patch_templates
    ):
        request, template = _mock_request(_patch_templates)
        request.url_for.return_value = "https://learntocloud.guide/phase/1/perms"
        phase = _fake_phase()
        phase.lessons = [
            Lesson(
                title="Perms", file="p.md", slug="perms", markdown="#", study_prompt="Q"
            )
        ]

        with patch(
            "learn_to_cloud.routes.pages_routes.get_phase_by_slug",
            return_value=phase,
        ):
            await lesson_page(request, phase_id=1, slug="perms", account=None)

        request.url_for.assert_called_once_with("lesson_page", phase_id=1, slug="perms")
        context = template.call_args[0][2]
        assert context["study_url"] == copilot_app_session_url(
            "Q\n\nLesson: https://learntocloud.guide/phase/1/perms"
        )
        assert context["study_copy_url"] == "/prompts#study-1-perms"

    async def test_lesson_context_includes_anchored_html_toc_and_navigation(
        self, _patch_templates
    ):
        request, template = _mock_request(_patch_templates)
        phase = _fake_phase()
        phase.lessons = [
            Lesson(
                title="Intro",
                file="i.md",
                slug="intro",
                markdown="## Start\n",
                study_prompt="Quiz me.",
            ),
            Lesson(
                title="Perms",
                file="p.md",
                slug="perms",
                markdown="## Manage permissions\n",
                study_prompt="Quiz me.",
            ),
        ]

        with patch(
            "learn_to_cloud.routes.pages_routes.get_phase_by_slug",
            return_value=phase,
        ):
            await lesson_page(request, phase_id=1, slug="perms", account=None)

        context = template.call_args[0][2]
        assert '<h2 id="manage-permissions">' in context["lesson_html"]
        assert context["lesson_toc"] == [
            {"id": "manage-permissions", "title": "Manage permissions", "level": 2}
        ]
        assert context["prev_link"] == {"name": "Intro", "url": "/phase/1/intro"}
        assert context["next_link"]["url"] == "/phase/1"


@pytest.mark.unit
class TestAnalyticsPage:
    """Tests for the public analytics routes."""

    async def test_analytics_renders_with_traffic_context(self, _patch_templates):
        request, template = _mock_request(_patch_templates)
        mock_db = AsyncMock()
        mock_traffic = MagicMock()

        with patch(
            "learn_to_cloud.routes.pages_routes.get_site_traffic_summary",
            autospec=True,
            return_value=mock_traffic,
        ) as get_traffic:
            await analytics_page(request, mock_db, account=None)

        get_traffic.assert_awaited_once_with(mock_db)
        assert template.call_args[0][1] == "pages/analytics.html"
        ctx = template.call_args[0][2]
        assert ctx["traffic"] is mock_traffic
        assert ctx["user"] is None

    async def test_former_urls_redirect_permanently_to_analytics(self):
        response = await analytics_page_redirect()

        assert response.status_code == 308
        assert response.headers["location"] == "/analytics"
