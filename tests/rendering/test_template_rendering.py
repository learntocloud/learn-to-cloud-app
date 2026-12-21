"""Rendered-HTML tests for phase and dashboard progress states."""

from datetime import date, datetime
from html.parser import HTMLParser
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import pytest

from learn_to_cloud.curriculum.reads import LessonStudyPrompt, PhaseStudyPrompts
from learn_to_cloud.curriculum.yaml_loader import get_all_phases_from_yaml
from learn_to_cloud.rendering.feedback import feedback_tasks_and_passed
from learn_to_cloud.rendering.requirement_cards import (
    UnavailableCardContext,
    build_requirement_card_context,
)
from learn_to_cloud.rendering.templates import templates
from learn_to_cloud.schemas.verification import SubmissionData
from learn_to_cloud.services.site_traffic_summary import build_site_traffic_summary
from learn_to_cloud.services.verification_page_service import (
    VerificationAttemptHistoryItem,
)
from tests.support.requirement_factories import (
    career_reflection_requirement,
    ctf_token_requirement,
    deployed_api_requirement,
    journal_api_verifier_requirement,
)

_ENV = templates.env


@pytest.mark.unit
def test_code_blocks_keep_independent_clipboard_targets():
    html = _ENV.from_string(
        '{% from "macros/code_block.html" import copy_code %}'
        '{{ copy_code("first command") }}{{ copy_code("second command") }}'
    ).render()

    assert html.count('x-data="copyButton"') == 2
    assert html.count('x-ref="code"') == 2
    assert html.count("copy($refs.code.textContent)") == 2
    assert "first command" in html
    assert "second command" in html


def _base_ctx(**overrides: object) -> dict[str, object]:
    ctx: dict[str, object] = dict(
        request=SimpleNamespace(url=SimpleNamespace(path="/")),
        static_url=lambda p: f"/static/{p}",
        frontend_telemetry=None,
        now=datetime(2026, 1, 1),
        user=SimpleNamespace(
            github_username="tester", display_name="Tester", avatar_url=None
        ),
    )
    ctx.update(overrides)
    return ctx


def _render(template_name: str, **ctx: object) -> str:
    return _ENV.get_template(template_name).render(**_base_ctx(**ctx))


@pytest.mark.unit
def test_prompts_page_lists_study_loop_prompts_and_lesson_anchors():
    html = _render(
        "pages/prompts.html",
        study_groups=[
            PhaseStudyPrompts(
                phase_order=1,
                phase_name="Linux",
                prompts=(
                    LessonStudyPrompt(
                        text="<script>alert(1)</script>\n\nLesson: https://x.test/a",
                        lesson_title="File permissions",
                        lesson_url="/phase/1/perms",
                        anchor="study-1-perms",
                    ),
                ),
            )
        ],
    )

    assert 'href="/prompts" aria-current="page"' in html
    assert (
        html.index('<section id="clarify"')
        < html.index('<section id="verify"')
        < html.index('<section id="study"')
    )
    assert 'x-data="openAnchorDetails"' in html
    assert (
        html.index("<details")
        < html.index("Phase 1: Linux")
        < html.index('<div id="study-1-perms" class="scroll-mt-20">')
    )
    assert "1 prompt<" in html
    assert 'href="/phase/1/perms"' in html
    assert "<script>alert(" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;\n\nLesson: https://x.test/a" in html
    assert html.count('x-ref="code"') == 3
    assert html.count("whitespace-pre-wrap") == 3


def _report_links(html: str) -> list[dict[str, str | None]]:
    class ReportLinkParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.links: list[dict[str, str | None]] = []

        def handle_starttag(self, tag, attrs):
            attributes = dict(attrs)
            if tag == "a" and "data-report-issue" in attributes:
                self.links.append(attributes)

    parser = ReportLinkParser()
    parser.feed(html)
    return parser.links


def _assert_report_form(
    link: dict[str, str | None], template: str, location: str
) -> None:
    url = urlparse(link["href"] or "")
    assert url.netloc == "github.com"
    assert url.path == "/learntocloud/learn-to-cloud-app/issues/new"
    assert parse_qs(url.query) == {"template": [template], "location": [location]}
    assert link["target"] == "_blank"
    assert link["rel"] == "noopener noreferrer"
    assert link["hx-boost"] == "false"
    assert "data-issue-labels" not in link


@pytest.mark.unit
def test_lesson_report_link_opens_content_form_without_javascript():
    lesson = SimpleNamespace(title="File permissions", slug="perms", markdown="Hi")
    html = _render(
        "pages/lesson.html",
        lesson=lesson,
        phase=SimpleNamespace(order=1, name="Linux", lessons=[lesson]),
        phase_id=1,
        lesson_number=1,
        next_link={"name": "Phase 1 verification", "url": "/phase/1/verification"},
    )

    (link,) = _report_links(html)
    _assert_report_form(link, "content_problem.yml", "phase=1, lesson=perms")
    assert link["data-issue-title"] == "Issue with File permissions"
    assert 'href="/phase/1#lesson-1"' in html
    assert "Lesson 1 of 1" in html
    assert 'href="/phase/1/verification"' in html
    assert "Copilot app" not in html


@pytest.mark.unit
def test_lesson_study_link_opens_launcher_outside_htmx():
    lesson = SimpleNamespace(title="File permissions", slug="perms", markdown="Hi")
    html = _render(
        "pages/lesson.html",
        lesson=lesson,
        phase=SimpleNamespace(order=1, name="Linux", lessons=[lesson]),
        phase_id=1,
        lesson_number=1,
        next_link={"name": "Next", "url": "/phase/1/next"},
        study_url="https://github.com/copilot/app/launch?open=ghapp%3A%2F%2Fx&y",
        study_copy_url="/prompts#study-1-perms",
    )

    assert (
        '<a href="https://github.com/copilot/app/launch?open=ghapp%3A%2F%2Fx&amp;y"'
        ' target="_blank" rel="noopener noreferrer" hx-boost="false"'
    ) in html
    link_at = html.index("Test your understanding with GitHub Copilot")
    copy_at = html.index('href="/prompts#study-1-perms" hx-boost="false"')
    assert link_at < copy_at < html.index('href="/phase/1/next"')


@pytest.mark.unit
def test_privacy_describes_diagnostics_and_separate_retention():
    html = _render("pages/privacy.html")
    assert "query values are removed from URL fields" in html
    assert "reflection text" in html
    assert "does not erase database backups" in html
    assert "Microsoft Foundry / Azure OpenAI" not in html


@pytest.mark.unit
def test_browser_sdk_collects_errors_without_persistent_tracking():
    html = _render(
        "pages/privacy.html",
        frontend_telemetry={
            "connection_string": "InstrumentationKey=synthetic",
            "sampling_percentage": 100,
        },
    )
    assert "cookieCfg: { enabled: false }" in html
    assert "isStorageUseDisabled: true" in html
    assert "enableUnhandledPromiseRejectionTracking: true" in html
    assert "disableAjaxTracking: true" not in html
    assert "disableFetchTracking: true" not in html
    assert "disableExceptionTracking: true" not in html
    assert "enableAutoRouteTracking: true" not in html


@pytest.mark.unit
class TestHomePage:
    def test_lists_every_phase_and_lesson_without_ctas(self):
        html = _render(
            "pages/home.html",
            user=None,
            phases=[
                SimpleNamespace(
                    order=0,
                    name="Technical Foundations",
                    has_verification=False,
                    lessons=[
                        SimpleNamespace(title="Prepare to learn", slug="how-to-learn"),
                        SimpleNamespace(title="Read the guide", slug=None),
                    ],
                ),
                SimpleNamespace(
                    order=1, name="Linux", has_verification=True, lessons=[]
                ),
            ],
        )
        main = html.split("<main", 1)[1].split("</main>", 1)[0]

        assert 'id="curriculum"' in main
        assert "2 phases &middot; 2 lessons" in main
        assert 'href="/phase/0"' in main
        assert 'href="/phase/0/how-to-learn"' in main
        assert 'href="/phase/0#lesson-2"' in main
        assert "0.2</span>" in main
        assert 'x-data="{ open: false }"' in main
        assert 'href="/phase/1"' in main
        assert 'aria-controls="phase-1-lessons"' not in main
        assert 'aria-label="Help and community"' in main
        (link,) = _report_links(main)
        _assert_report_form(link, "app_problem.yml", "page=home")
        assert "Start learning" not in main
        assert "button-primary" not in main
        assert 'href="/dashboard"' not in main

    @staticmethod
    def _progress(*, is_complete, verified=(0, 0)) -> SimpleNamespace:
        return SimpleNamespace(
            is_complete=is_complete,
            verification=SimpleNamespace(
                requirements_verified=verified[0], requirements_required=verified[1]
            ),
        )

    def test_signed_in_learner_sees_continue_link_and_only_complete_marks(self):
        phases = [
            SimpleNamespace(order=0, name="Zero"),
            SimpleNamespace(order=1, name="Linux"),
            SimpleNamespace(order=2, name="Python"),
        ]
        dashboard = SimpleNamespace(
            is_program_complete=False,
            continue_phase=SimpleNamespace(
                destination_url="/phase/1", label="Phase 1: Linux"
            ),
            phases=[
                SimpleNamespace(order=0, progress=self._progress(is_complete=True)),
                SimpleNamespace(
                    order=1,
                    progress=self._progress(is_complete=False, verified=(1, 2)),
                ),
            ],
        )
        html = _render(
            "pages/home.html",
            phases=phases,
            dashboard=dashboard,
        )
        main = html.split("<main", 1)[1].split("</main>", 1)[0]

        assert "Continue:" in main
        assert "Phase 1: Linux" in main
        assert main.count(">Complete<") == 1
        assert "1/2 verified" not in main
        assert 'href="/dashboard"' not in main

    def test_graduate_is_linked_to_done_page(self):
        html = _render(
            "pages/home.html",
            phases=[SimpleNamespace(order=0, name="Zero")],
            dashboard=SimpleNamespace(
                is_program_complete=True, continue_phase=None, phases=[]
            ),
        )
        main = html.split("<main", 1)[1].split("</main>", 1)[0]

        assert "You completed the program." in main
        assert 'href="/done"' in main

    def test_new_learner_is_pointed_at_first_phase(self):
        html = _render(
            "pages/home.html",
            phases=[SimpleNamespace(order=0, name="Zero")],
            dashboard=SimpleNamespace(
                is_program_complete=False, continue_phase=None, phases=[]
            ),
        )
        main = html.split("<main", 1)[1].split("</main>", 1)[0]

        assert "Start:" in main
        assert main.count('href="/phase/0"') == 2

    @pytest.mark.parametrize("signed_in", [False, True])
    def test_missing_curriculum_shows_recovery_in_hero(self, signed_in):
        ctx = {} if signed_in else {"user": None}
        html = _render("pages/home.html", phases=[], **ctx)
        hero = html.split('aria-labelledby="home-heading"', 1)[1].split(
            "</section>", 1
        )[0]
        main = html.split("<main", 1)[1].split("</main>", 1)[0]

        assert "The learning path is temporarily unavailable." in hero
        assert 'href="/" hx-boost="false"' in hero
        assert 'href="/faq"' in hero
        assert 'id="curriculum"' not in main
        assert 'href="/phase/' not in main


def _requirement(slug: str, name: str, description: str = ""):

    return ctf_token_requirement(
        slug=slug,
        name=name,
        description=description,
    )


def _submission(
    *,
    is_validated: bool,
    verification_completed: bool = False,
    validation_message: str | None = None,
    submitted_value: str = "",
    validated_at: datetime | None = None,
) -> SubmissionData:
    return SubmissionData(
        is_validated=is_validated,
        verification_completed=verification_completed,
        validation_message=validation_message,
        submitted_value=submitted_value,
        validated_at=validated_at,
    )


def _card_contexts(
    requirements: list[Any],
    submissions_by_req: dict[str, SubmissionData],
) -> dict[str, object]:
    """Build the same card_contexts_by_req shape pages_routes.py builds."""
    return {
        req.slug: build_requirement_card_context(
            requirement=req,
            github_username="tester",
            submission=submissions_by_req.get(req.slug),
        )
        for req in requirements
    }


@pytest.mark.unit
def test_phase5_delivery_feedback_renders_in_shared_panel():
    html = _render(
        "partials/verification_feedback.html",
        feedback_tasks=[
            {
                "name": "deployment",
                "passed": False,
                "message": (
                    "The latest production deployment was not made by the "
                    "deploy job in this run."
                ),
                "next_steps": "Give the deploy job a production environment.",
            }
        ],
        feedback_passed=0,
        requirement_slug="devops-implementation",
    )

    assert "deployment" in html
    assert "not made by the deploy job" in html
    assert "Give the deploy job a production environment." in html
    assert 'id="feedback-panel-devops-implementation"' in html


@pytest.mark.unit
def test_failing_feedback_panel_opens_by_default():
    """A failed grade shows its per-dimension rationale without a click (#699)."""
    html = _render(
        "partials/verification_feedback.html",
        feedback_tasks=[
            {
                "name": "Logging",
                "passed": False,
                "message": "No structured logging found.",
                "next_steps": "Add a logger to the create endpoint.",
            },
            {"name": "Validation", "passed": True, "message": "Looks good."},
        ],
        feedback_passed=1,
        requirement_slug="journal-api-implementation",
    )

    assert 'x-data="{ expanded: true }"' in html
    assert "1/2 automated checks passed — what to fix" in html
    assert "No structured logging found." in html
    assert "Add a logger to the create endpoint." in html


@pytest.mark.unit
def test_passing_feedback_panel_stays_collapsed():
    """A passing grade with no advice stays a bare summary."""
    html = _render(
        "partials/verification_feedback.html",
        feedback_tasks=[{"name": "Logging", "passed": True, "message": "Good."}],
        feedback_passed=1,
        requirement_slug="journal-api-implementation",
    )

    assert 'x-data="{ expanded: false }"' in html
    assert "Review summary" in html
    assert "suggestion" not in html


@pytest.mark.unit
def test_passing_feedback_panel_keeps_next_steps():
    """A verified requirement can't be resubmitted, so its advice must survive."""
    html = _render(
        "partials/verification_feedback.html",
        feedback_tasks=[
            {
                "name": "Error Handling",
                "passed": True,
                "message": "Endpoints return the right status codes.",
                "next_steps": "Consider parsing the LLM JSON more defensively.",
            },
            {"name": "Logging", "passed": True, "message": "Good."},
        ],
        feedback_passed=2,
        requirement_slug="journal-api-implementation",
    )

    assert "Review summary" in html
    assert "Consider parsing the LLM JSON more defensively." in html


@pytest.mark.unit
def test_passing_feedback_panel_pluralizes_suggestions():
    html = _render(
        "partials/verification_feedback.html",
        feedback_tasks=[
            {"name": "A", "passed": True, "message": "ok", "next_steps": "do x"},
            {"name": "B", "passed": True, "message": "ok", "next_steps": "do y"},
        ],
        feedback_passed=2,
        requirement_slug="journal-api-implementation",
    )

    assert "Review summary" in html
    assert "do x" in html
    assert "do y" in html


@pytest.mark.unit
def test_structured_feedback_uses_required_counts_and_groups_suggestions():
    html = _render(
        "partials/verification_feedback.html",
        feedback_tasks=[
            {
                "name": "Journal API review",
                "passed": True,
                "message": "The implementation meets the required rubric.",
                "criteria": [
                    {
                        "id": "logging",
                        "label": "Application logging",
                        "kind": "required",
                        "status": "met",
                        "explanation": "Logging is configured in api/main.py.",
                        "next_steps": "",
                        "evidence": [{"label": "api/main.py", "url": None}],
                    },
                    {
                        "id": "validation",
                        "label": "Request validation",
                        "kind": "required",
                        "status": "met",
                        "explanation": "Typed request models validate input.",
                        "next_steps": "",
                        "evidence": [],
                    },
                    {
                        "id": "clarity",
                        "label": "Pythonic clarity",
                        "kind": "quality",
                        "status": "not_met",
                        "explanation": "One dependency is implicit.",
                        "next_steps": "Inject the dependency explicitly.",
                        "evidence": [],
                    },
                ],
            }
        ],
        feedback_passed=1,
        requirement_slug="journal-api-implementation",
    )

    assert "2 of 2 required checks passed" in html
    assert "1 suggestion" in html
    assert "Required checks" in html
    assert "Suggestions" in html
    assert "Application logging" in html
    assert "Evidence reviewed" in html


@pytest.mark.unit
def test_verified_feedback_links_only_safe_repository_evidence():
    tasks, passed = feedback_tasks_and_passed(
        {
            "tasks": [
                {
                    "name": "Journal API review",
                    "passed": True,
                    "message": "The implementation passed.",
                    "criteria": [
                        {
                            "id": "logging",
                            "label": "Application logging",
                            "kind": "required",
                            "status": "met",
                            "explanation": "Logging is configured.",
                            "evidence_refs": ["api/main.py", "../secret", "CI status"],
                        }
                    ],
                }
            ],
            "passed": 1,
        }
    )
    card = build_requirement_card_context(
        requirement=_requirement("journal-api", "Journal API"),
        github_username="tester",
        submission=_submission(
            is_validated=True,
            verification_completed=True,
            submitted_value="https://github.com/tester/journal-starter",
        ),
        feedback_tasks=tasks,
        feedback_passed=passed,
    )

    html = _render("partials/verified_requirement_row.html", card=card)

    assert "tester/journal-starter" in html
    assert "Repository:" not in html
    assert "https://github.com/tester/journal-starter/blob/HEAD/api/main.py" in html
    assert "blob/HEAD/../secret" not in html
    assert "blob/HEAD/CI%20status" not in html
    (link,) = _report_links(html)
    _assert_report_form(link, "app_problem.yml", "requirement=journal-api")
    assert "tester" not in (link["href"] or "")


@pytest.mark.unit
class TestPhaseVerificationLocked:
    """The gated branch of pages/verification_phase.html."""

    def _render_phase(
        self,
        requirements: list[Any],
        submissions_by_req: dict[str, SubmissionData],
    ) -> str:
        return _render(
            "pages/verification_phase.html",
            phase=SimpleNamespace(name="Phase 6", description="", order=6),
            phase_progress=SimpleNamespace(
                verification=SimpleNamespace(
                    requirements_required=len(requirements),
                    requirements_verified=len(submissions_by_req),
                    percentage=0,
                    is_complete=False,
                )
            ),
            requirements=requirements,
            card_contexts_by_req=_card_contexts(requirements, submissions_by_req),
            verification_locked=True,
            prerequisite_phase_id=5,
            history=SimpleNamespace(
                items=[],
                page=1,
                has_previous=False,
                has_next=False,
            ),
        )

    def test_validated_requirement_renders_as_complete_when_locked(self):
        """A validated requirement shows the green verified row, not a padlock."""
        req = _requirement("security-scanning", "Enable Security Scanning")
        submission = _submission(is_validated=True, verification_completed=True)

        html = self._render_phase([req], {"security-scanning": submission})

        assert 'id="requirement-security-scanning"' in html
        assert "Enable Security Scanning" in html
        assert 'data-verification-state="passed"' in html
        # The gating explainer still appears for the phase overall.
        assert "Submissions open after Phase 5 is verified" in html

    def test_lock_explainer_precedes_capstone_markdown(self):
        """The explainer sits in the header, above long capstone instructions."""
        req = _requirement("ci-status", "CI Status")

        html = self._render_phase([req], {})

        assert "data-verification-lock" in html
        assert html.index("data-verification-lock") < html.index("</header>")
        assert 'href="/phase/5/verification"' in html

    def test_unvalidated_requirement_stays_locked_when_gated(self):
        """A not-yet-validated requirement keeps the padlock row."""
        req = _requirement("ci-status", "CI Status")

        html = self._render_phase([req], {})

        assert "Locked" in html
        assert "text-green-800 dark:text-green-200" not in html

    def test_mixed_shows_validated_complete_and_other_locked(self):
        """Validated and unvalidated requirements render differently."""
        done = _requirement("security-scanning", "Enable Security Scanning")
        todo = _requirement("ci-status", "CI Status")
        submission = _submission(is_validated=True, verification_completed=True)

        html = self._render_phase([done, todo], {"security-scanning": submission})

        assert 'id="requirement-security-scanning"' in html
        assert 'data-verification-state="passed"' in html
        assert "Locked" in html


@pytest.mark.unit
class TestPhaseVerificationCardStates:
    """The unlocked branch's cards in pages/verification_phase.html."""

    def _render_phase(
        self,
        requirements: list[Any],
        submissions_by_req: dict[str, SubmissionData],
    ) -> str:
        return _render(
            "pages/verification_phase.html",
            phase=SimpleNamespace(name="Phase 1", description="", order=1),
            phase_progress=SimpleNamespace(
                verification=SimpleNamespace(
                    requirements_required=len(requirements),
                    requirements_verified=len(submissions_by_req),
                    percentage=0,
                    is_complete=False,
                )
            ),
            requirements=requirements,
            card_contexts_by_req=_card_contexts(requirements, submissions_by_req),
            verification_locked=False,
            prerequisite_phase_id=None,
            history=SimpleNamespace(
                items=[],
                page=1,
                has_previous=False,
                has_next=False,
            ),
        )

    def test_not_started_shows_form_no_pill(self):
        req = _requirement("ci-status", "CI Status")
        html = self._render_phase([req], {})
        assert "Needs work" not in html
        assert "Verified" not in html
        assert 'hx-post="/htmx/verifications/ci-status/submit/value"' in html
        assert 'name="requirement_slug"' not in html
        assert ':disabled="!valid"' in html
        assert 'href="/phase/1"' in html
        assert "0 of 1 requirements verified" in html
        assert 'role="progressbar"' not in html

    def test_token_form_uses_configured_length_limits(self):

        req = ctf_token_requirement(
            slug="linux-token",
            name="Linux token",
            placeholder="Paste token",
            min_length=200,
            max_length=2048,
        )

        html = self._render_phase([req], {})

        assert 'minlength="200"' in html
        assert 'maxlength="2048"' in html
        assert 'autocomplete="off"' in html
        assert 'spellcheck="false"' in html

    def test_deployed_url_form_uses_url_constraints(self):

        req = deployed_api_requirement(
            slug="deployed-api",
            min_length=8,
        )

        html = self._render_phase([req], {})

        assert 'type="url"' in html
        assert 'minlength="8"' in html
        assert 'maxlength="2048"' in html
        assert 'autocomplete="url"' in html

    def test_reflection_form_constrains_every_answer(self):

        req = career_reflection_requirement(
            slug="career-reflection",
            min_answer_length=200,
            question_count=3,
        )

        html = self._render_phase([req], {})

        assert html.count('name="answers"') == 3
        assert html.count('minlength="200"') == 3
        assert html.count('maxlength="6000"') == 3

    def test_failed_shows_needs_work_pill_and_learner_message(self):
        req = _requirement("ci-status", "CI Status")
        submission = _submission(
            is_validated=False,
            verification_completed=True,
            validation_message="CI is not green yet.",
        )
        html = self._render_phase([req], {"ci-status": submission})
        assert "Needs work" in html
        assert "CI is not green yet." in html
        assert "Verification incomplete" not in html

    def test_unavailable_shows_service_banner_not_learner_failure(self):
        """Regression: a persisted server_error/cancelled outcome must not
        render identically to a real learner failure (previously the phase
        page hardcoded server_error=False for every card)."""
        req = _requirement("ci-status", "CI Status")
        submission = _submission(is_validated=False, verification_completed=False)
        html = self._render_phase([req], {"ci-status": submission})
        assert "Verification incomplete" in html
        assert "Needs work" not in html
        assert "Verification stopped before it could finish." in html
        assert "Your work was not judged to have failed." in html
        assert "You can try again" in html
        assert "report the issue" in html
        assert "not counted against your rate limit" not in html

    def test_passed_shows_verified_pill(self):
        req = _requirement("ci-status", "CI Status")
        submission = _submission(is_validated=True, verification_completed=True)
        html = self._render_phase([req], {"ci-status": submission})
        # A passed requirement renders via the verified row, not the
        # full interactive card -- see partials/verified_requirement_row.html.
        assert 'id="requirement-ci-status"' in html
        assert 'data-verification-state="passed"' in html
        assert "Verified" in html

    def test_passed_keeps_requirement_context_visible(self):
        """A verified requirement keeps its evidence on screen (#701)."""
        req = _requirement(
            "ci-status",
            "CI Status",
            description="Submit your Journal API fork URL",
        )
        submission = _submission(
            is_validated=True,
            verification_completed=True,
            submitted_value="https://github.com/tester/journal-api",
            validated_at=datetime(2026, 7, 29, 12, 0),
        )
        html = self._render_phase([req], {"ci-status": submission})

        assert "Submit your Journal API fork URL" not in html
        assert "https://github.com/tester/journal-api" in html
        assert "Verified Jul 29, 2026" in html
        assert "Report a problem" in html

    def test_passed_does_not_echo_non_url_submissions(self):
        """Tokens and long free text are not dumped back into the summary."""
        req = _requirement("career-reflection", "Career Reflection")
        submission = _submission(
            is_validated=True,
            verification_completed=True,
            submitted_value="a very long written reflection " * 50,
            validated_at=datetime(2026, 7, 29, 12, 0),
        )
        html = self._render_phase([req], {"career-reflection": submission})

        assert "Graded:" not in html
        assert "a very long written reflection" not in html
        assert "Verified Jul 29, 2026" in html

    def test_readonly_derived_url_is_explained(self):
        """The auto-derived, read-only field says why it can't be edited (#701)."""

        req = journal_api_verifier_requirement(
            slug="journal-api",
            name="Journal API",
            required_repo="learntocloud/journal-api",
        )
        html = self._render_phase([req], {})

        assert "readonly" in html
        assert 'hx-post="/htmx/verifications/journal-api/submit/derived"' in html
        assert 'name="submitted_value"' not in html
        assert "Why can't I edit this URL?" in html
        assert "organization" in html

    def test_card_omits_requirement_description(self):
        """The verification guide above the cards already carries it."""
        req = _requirement(
            "linux-token",
            "Linux token",
            description="Paste the completion token.",
        )

        html = self._render_phase([req], {})

        assert "Paste the completion token." not in html
        assert "Linux token" in html

    def test_failed_feedback_precedes_resubmission_form(self):
        req = _requirement("journal-api", "Journal API")
        submission = _submission(
            is_validated=False,
            verification_completed=True,
            validation_message="The implementation needs work.",
        )
        feedback_tasks, feedback_passed = feedback_tasks_and_passed(
            {
                "tasks": [
                    {
                        "name": "Logging",
                        "passed": False,
                        "message": "Structured logging is missing.",
                    }
                ],
                "passed": 0,
            }
        )
        card = build_requirement_card_context(
            requirement=req,
            github_username="tester",
            submission=submission,
            feedback_tasks=feedback_tasks,
            feedback_passed=feedback_passed,
        )

        html = _render("partials/requirement_card.html", card=card)

        assert html.index("Structured logging is missing.") < html.index("<form")


@pytest.mark.unit
def test_phase_page_links_to_verification_workspace_without_rendering_form():
    phase_progress = SimpleNamespace(
        is_complete=False,
        verification=SimpleNamespace(
            requirements_required=2,
            requirements_verified=1,
            percentage=50.0,
            is_complete=False,
        ),
    )

    html = _render(
        "pages/phase.html",
        phase=SimpleNamespace(
            name="Phase 4",
            description="",
            order=4,
            estimated_learning_time=SimpleNamespace(minimum_hours=4, maximum_hours=6),
            estimated_project_time=SimpleNamespace(minimum_hours=2, maximum_hours=4),
            project_summary="Deploy the project.",
            prerequisites=["Phase 3"],
            required_for_graduation=True,
            lessons=[],
        ),
        phase_progress=phase_progress,
        has_verification=True,
    )

    assert 'href="/phase/4/verification"' in html
    assert "1/2 verified" in html
    assert 'hx-post="/htmx/github/submit"' not in html


@pytest.mark.unit
def test_phase_page_marks_locked_verification_row():
    html = _render(
        "pages/phase.html",
        phase=SimpleNamespace(
            name="Phase 5",
            description="",
            order=5,
            required_for_graduation=True,
            lessons=[],
        ),
        phase_progress=SimpleNamespace(
            is_complete=False,
            verification=SimpleNamespace(
                requirements_required=2,
                requirements_verified=0,
                percentage=0,
                is_complete=False,
            ),
        ),
        has_verification=True,
        verification_locked=True,
        prerequisite_phase_id=4,
    )

    assert "Opens after Phase 4" in html
    assert "0/2 verified" not in html


@pytest.mark.unit
def test_phase_page_lists_every_lesson():
    phase = get_all_phases_from_yaml()[1]
    html = _render(
        "pages/phase.html",
        phase=phase,
        phase_progress=SimpleNamespace(
            is_complete=False,
            verification=SimpleNamespace(
                requirements_required=2,
                requirements_verified=0,
                percentage=0,
                is_complete=False,
            ),
        ),
        has_verification=True,
    )
    main = html.split("<main", 1)[1].split("</main>", 1)[0]

    assert " steps" not in main
    assert "0/2 verified" in main
    assert "Start:" not in main
    assert 'type="checkbox"' not in main
    for number, lesson in enumerate(phase.lessons, start=1):
        assert f'id="lesson-{number}"' in main
        if lesson.has_page:
            assert f'href="/phase/1/{lesson.slug}"' in main


@pytest.mark.unit
def test_phase_complete_line_links_directly_to_next_phase():
    phases = get_all_phases_from_yaml()
    phase = phases[1]
    next_phase = phases[2]

    html = _render(
        "partials/phase_complete_next.html",
        phase=phase,
        next_phase=next_phase,
        next_phase_start_url=f"/phase/{next_phase.order}?from_phase={phase.order}",
    )

    assert "Phase 1 complete." in html
    assert 'href="/phase/2?from_phase=1"' in html
    assert 'data-telemetry-event="next_phase_cta_clicked"' in html


@pytest.mark.unit
def test_required_curriculum_completion_offers_optional_job_prep():
    phases = get_all_phases_from_yaml()
    phase = phases[6]
    next_phase = phases[7]

    html = _render(
        "partials/phase_complete_next.html",
        phase=phase,
        next_phase=next_phase,
        next_phase_start_url=f"/phase/{next_phase.order}?from_phase={phase.order}",
    )

    assert "You completed the required curriculum." in html
    assert "Optional next:" in html
    assert "Phase 7 &middot;" in html


@pytest.mark.unit
def test_final_phase_completion_links_to_done_page():
    phase = get_all_phases_from_yaml()[-1]

    html = _render(
        "partials/phase_complete_next.html",
        phase=phase,
        next_phase=None,
        next_phase_start_url=None,
    )

    assert f"Phase {phase.order} complete." in html
    assert 'href="/done"' in html
    assert "/#curriculum" not in html


@pytest.mark.unit
def test_phase_verification_renders_paginated_safe_attempt_history():
    requirement = _requirement("journal-api", "Journal API")
    history_item = SimpleNamespace(
        id="history-id",
        requirement=requirement,
        outcome="failed",
        status_label="Needs work",
        status_variant="error",
        validation_message="The required endpoint is missing.",
        display_message="The required endpoint is missing.",
        feedback_tasks=[
            {
                "name": "API shape",
                "passed": False,
                "message": "No health endpoint was found.",
                "next_steps": "Add GET /health.",
            }
        ],
        feedback_passed=0,
        completed_at=datetime(2026, 8, 28, 18, 0),
    )
    phase_progress = SimpleNamespace(
        verification=SimpleNamespace(
            requirements_required=1,
            requirements_verified=0,
            percentage=0,
            is_complete=False,
        )
    )

    html = _render(
        "pages/verification_phase.html",
        phase=SimpleNamespace(name="Phase 3", description="", order=3),
        phase_progress=phase_progress,
        requirements=[],
        card_contexts_by_req={},
        verification_locked=False,
        prerequisite_phase_id=None,
        history=SimpleNamespace(
            items=[history_item],
            page=2,
            has_previous=True,
            has_next=True,
        ),
    )

    assert "Past attempts" in html
    assert "The required endpoint is missing." in html
    assert "No health endpoint was found." in html
    assert "Add GET /health." in html
    assert "submitted-token-value" not in html
    assert 'href="/phase/3/verification?history_page=1"' in html
    assert 'href="/phase/3/verification?history_page=3"' in html
    assert "<details open>" in html


@pytest.mark.unit
@pytest.mark.parametrize(
    ("is_complete", "expected_href"),
    [(False, "/phase/4"), (True, "/phase/4?from_phase=3")],
)
def test_verification_page_ends_with_next_phase_link(is_complete, expected_href):
    html = _render(
        "pages/verification_phase.html",
        phase=SimpleNamespace(name="Phase 3", description="", order=3),
        phase_progress=SimpleNamespace(
            is_complete=is_complete,
            verification=SimpleNamespace(
                requirements_required=1,
                requirements_verified=int(is_complete),
                percentage=100 if is_complete else 0,
                is_complete=is_complete,
            ),
        ),
        requirements=[],
        card_contexts_by_req={},
        verification_locked=False,
        prerequisite_phase_id=None,
        history=SimpleNamespace(items=[], page=1, has_previous=False, has_next=False),
        next_phase=SimpleNamespace(
            order=4,
            name="Cloud Platform",
            required_for_graduation=True,
            short_description="",
            estimated_learning_time=SimpleNamespace(minimum_hours=1, maximum_hours=2),
            estimated_project_time=SimpleNamespace(minimum_hours=1, maximum_hours=2),
            project_summary="",
        ),
        next_phase_start_url="/phase/4?from_phase=3",
    )
    help_idx = html.index('aria-label="Help and community"')
    help_aside = html[
        html.rindex("<aside", 0, help_idx) : html.index("</aside>", help_idx)
    ]

    assert f'href="{expected_href}"' in html
    assert ("Phase 3 complete." in html) is is_complete
    assert ("next_phase_cta_clicked" in html) is is_complete
    assert "Phase 4 &middot; Cloud Platform</a>" in html
    assert '<footer class="lg:hidden' in html
    assert 'aria-label="Footer"' in help_aside


@pytest.mark.unit
@pytest.mark.parametrize(
    "cause",
    [None, "GitHub API error (401). Try again later.", "<script>unsafe</script>"],
)
@pytest.mark.parametrize(
    "error_code", [None, "evidence.total_limit", "evidence.changed", "unknown"]
)
def test_incomplete_history_and_current_card_share_safe_explanation(cause, error_code):
    requirement = _requirement("journal-api", "Journal API")
    item = VerificationAttemptHistoryItem(
        id=uuid4(),
        requirement=requirement,
        outcome="server_error",
        validation_message=cause,
        feedback_tasks=[],
        feedback_passed=0,
        completed_at=None,
        error_code=error_code,
    )
    card = build_requirement_card_context(
        requirement=requirement,
        github_username="alice",
        submission=_submission(is_validated=False, validation_message=cause).model_copy(
            update={"error_code": error_code}
        ),
    )
    html = _render(
        "pages/verification_phase.html",
        phase=SimpleNamespace(name="Phase 3", description="", order=3),
        phase_progress=SimpleNamespace(
            verification=SimpleNamespace(
                requirements_required=1,
                requirements_verified=0,
                percentage=0,
                is_complete=False,
            )
        ),
        requirements=[requirement],
        card_contexts_by_req={requirement.slug: card},
        verification_locked=False,
        prerequisite_phase_id=None,
        history=SimpleNamespace(
            items=[item], page=1, has_previous=False, has_next=False
        ),
    )

    assert html.count("Verification incomplete") == 2
    assert html.count("Your work was not judged to have failed.") == 2
    assert html.count("Report this issue") == 2
    links = [
        link
        for link in _report_links(html)
        if link["data-issue-context"] == "requirement=journal-api"
    ]
    assert len(links) == 2
    for link in links:
        _assert_report_form(link, "app_problem.yml", "requirement=journal-api")
        assert link["data-issue-title"] == "Verification error: Journal API"
        assert "alice" not in (link["href"] or "")
        assert str(item.id) not in (link["href"] or "")
    assert "Needs work" not in html
    assert "<script>unsafe</script>" not in html
    assert isinstance(card, UnavailableCardContext)
    assert card.message == item.display_message
    if error_code == "evidence.total_limit":
        assert html.count("Retrying unchanged work may not help.") == 2
        assert "You can try again." not in html
    else:
        assert html.count("You can try again.") == 2
    if cause == "<script>unsafe</script>":
        assert html.count("&lt;script&gt;unsafe&lt;/script&gt;") == 2
    elif cause:
        assert html.count(cause) == 2


@pytest.mark.unit
def test_lesson_body_stays_visible_without_toggle_or_checkbox():
    phase = get_all_phases_from_yaml()[1]
    lesson = next(lesson for lesson in phase.lessons if lesson.description)
    html = _render(
        "partials/lesson_item.html",
        lesson=lesson,
        lesson_number=3,
        phase=phase,
    )

    assert 'id="lesson-3"' in html
    assert 'class="prose' in html
    page_lesson = next(lesson for lesson in phase.lessons if lesson.has_page)
    page_html = _render(
        "partials/lesson_item.html",
        lesson=page_lesson,
        lesson_number=1,
        phase=phase,
    )
    assert f'href="/phase/{phase.order}/{page_lesson.slug}"' in page_html
    assert 'class="prose' not in page_html
    assert "aria-expanded" not in html
    assert 'type="checkbox"' not in html


@pytest.mark.unit
def test_analytics_page_renders_activity_and_sidebar_link():
    community = SimpleNamespace(
        activity=SimpleNamespace(
            active_learners=42,
            attempts=75,
            projects_verified=20,
        ),
        phase_activity=[
            SimpleNamespace(
                label="Starting from Zero",
                active_learners=30,
                attempts=50,
                projects_verified=12,
            )
        ],
        graduates=[],
    )

    html = _render(
        "pages/analytics.html",
        community=community,
        user=None,
        curriculum_updated_on=date(2026, 12, 3),
    )

    assert '<h1 class="page-title">Analytics</h1>' in html
    assert '<time datetime="2026-12-03">Dec 3, 2026</time>' in html
    assert "42" in html
    assert "This week" in html
    assert "Starting from Zero" in html
    assert 'href="/analytics" aria-current="page"' in html
    assert 'href="/community"' not in html


@pytest.mark.unit
def test_analytics_page_renders_safe_external_resource_links():
    community = SimpleNamespace(
        activity=SimpleNamespace(
            active_learners=0,
            attempts=0,
            projects_verified=0,
        ),
        phase_activity=[],
        graduates=[],
    )

    html = _render(
        "pages/analytics.html",
        community=community,
        user=None,
    )

    expected_links = {
        "https://github.com/learntocloud/learn-to-cloud-app/discussions",
        "https://youtube.com/made-by-gps",
        "https://github.com/learntocloud/learn-to-cloud-app",
        "https://x.com/madebygps",
        "https://x.com/learntocloud",
    }
    for url in expected_links:
        assert f'href="{url}"' in html
    assert html.count('rel="noopener noreferrer"') >= len(expected_links)
    assert "No verification activity has been recorded in the past 7 days." in html
    assert "discord.gg" not in html
    assert "Ask a question" in html
    assert "Follow @madebygps" in html
    assert "Follow @learntocloud" in html


@pytest.mark.unit
def test_analytics_page_renders_site_traffic_chart_history_and_breakdowns():
    class TextCollector(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.chunks: set[str] = set()

        def handle_data(self, data: str) -> None:
            stripped = data.strip()
            if stripped:
                self.chunks.add(stripped)

    traffic = build_site_traffic_summary(
        [(date(2026, 11, day), 100) for day in range(1, 31)]
        + [
            (date(2026, 12, 1), 1500),
            (date(2026, 12, 2), 1800),
        ],
        page_rows=[("Starting from Zero - Learn to Cloud", 900)],
        country_rows=[("United States", 750)],
        referrer_rows=[("news.ycombinator.com", 320)],
    )
    community = SimpleNamespace(
        activity=SimpleNamespace(
            active_learners=0,
            attempts=0,
            projects_verified=0,
        ),
        phase_activity=[],
        graduates=[],
        traffic=traffic,
    )

    html = _render(
        "pages/analytics.html",
        community=community,
        user=None,
    )
    collector = TextCollector()
    collector.feed(html)

    assert "How the data is collected" in html
    assert "December 2026" in html
    assert "3,300" in html
    assert "1,650" in html
    assert "6,300" in html
    assert 'role="img"' in html
    assert "Daily page views for December 2026" in html
    assert "Monthly history" in html
    assert "November" in html
    assert "3,000" in html
    assert "Top pages" in html
    assert "Starting from Zero" in html
    assert "Top countries" in html
    assert "United States" in html
    assert "Top referring sites" in html
    assert {"news.ycombinator.com", "320"}.issubset(collector.chunks)
