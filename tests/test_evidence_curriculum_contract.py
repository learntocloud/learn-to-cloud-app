"""Keep the published submission contract aligned with grading evidence."""

import pytest

from learn_to_cloud.curriculum.catalog import load_curriculum_catalog
from learn_to_cloud.verification.ci_status import CAPSTONE_WORKFLOW_FILE
from learn_to_cloud.verification.devops_verification import (
    DEVOPS_ENVIRONMENT,
    DEVOPS_REQUIRED_JOBS,
    DEVOPS_VERSION_PATH,
    DEVOPS_WORKFLOW_FILE,
)
from learn_to_cloud.verification.tasks.base import RubricCriterion
from learn_to_cloud.verification.tasks.phase7 import (
    CAREER_REFLECTION_RUBRIC_TASK,
)

pytestmark = pytest.mark.unit


def _requirement(catalog, slug):
    return next(
        requirement
        for requirement in catalog.requirements_by_uuid.values()
        if requirement.slug == slug
    )


def _lessons_text(catalog, phase_slug):
    return catalog.phases_by_slug[phase_slug].model_dump_json(
        include={"lessons", "hands_on_verification"}
    )


def test_devops_run_and_job_contract_is_published() -> None:
    catalog = load_curriculum_catalog()
    requirement = _requirement(catalog, "devops-implementation")
    lessons_text = _lessons_text(catalog, "phase5")
    assert str(requirement.uuid) == "623a87ae-156f-42da-a83c-09241d523e00"
    assert requirement.submission_type == "devops_verification"
    for text in (requirement.description, lessons_text):
        assert f"`.github/workflows/{DEVOPS_WORKFLOW_FILE}`" in text
        assert "latest run" in text
        assert "current `main` commit" in text
        for job in DEVOPS_REQUIRED_JOBS:
            assert f"`{job}`" in text
        assert "Re-run all jobs" in text
        assert "run and job results" in text
        assert f"`{DEVOPS_ENVIRONMENT}`" in text
        assert f"`GET {DEVOPS_VERSION_PATH}`" in text
        assert "HTTPS" in text
        assert "public GHCR" not in text
        assert "Required evidence" not in text


def test_capstone_workflow_and_starter_link_are_published() -> None:
    catalog = load_curriculum_catalog()
    journal = _requirement(catalog, "journal-api-implementation")

    assert str(journal.uuid) == "d6201101-8873-447a-957a-0e5773627618"
    assert journal.submission_type == "journal_api_verifier"
    assert f"`{CAPSTONE_WORKFLOW_FILE}`" in journal.description
    assert "latest commit" in journal.description
    assert "`main` branch" in journal.description
    assert "canonical" not in journal.description
    assert "evidence limit" not in journal.description
    phase3_hov = catalog.phases_by_slug["phase3"].hands_on_verification
    assert phase3_hov is not None
    assert phase3_hov.markdown is not None
    assert "https://github.com/learntocloud/journal-starter" in phase3_hov.markdown


def test_phase7_uses_self_review_prompt_without_verification() -> None:
    catalog = load_curriculum_catalog()
    phase7 = catalog.phases_by_slug["phase7"]
    assert phase7.hands_on_verification is None
    assert catalog.requirements_by_phase_slug["phase7"] == ()
    assert all(
        requirement.submission_type != "career_reflection"
        for requirement in catalog.requirements_by_uuid.values()
    )

    review_lesson = next(
        lesson for lesson in phase7.lessons if lesson.slug == "review-your-readiness"
    )
    assert review_lesson.markdown is not None
    assert "```prompt" in review_lesson.markdown
    for criterion in CAREER_REFLECTION_RUBRIC_TASK.criteria:
        assert isinstance(criterion, RubricCriterion)
        assert criterion.label in review_lesson.markdown

    assert all(
        requirement.submission_type != "deployment_architecture"
        for requirement in catalog.requirements_by_phase_slug["phase4"]
    )
