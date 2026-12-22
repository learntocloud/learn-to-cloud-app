"""Integration tests for the internal learner funnel queries."""

import runpy
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from learn_to_cloud.curriculum.catalog import get_curriculum_catalog
from learn_to_cloud.models import User, VerificationAttempt, utcnow

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "learner_funnel.py"


def _attempt(user_id, requirement_uuid, outcome):
    return VerificationAttempt(
        user_id=user_id,
        requirement_uuid=requirement_uuid,
        snapshot_source="reconstructed",
        submission_value_kind="text",
        submitted_value="value",
        outcome=outcome,
        completed_at=utcnow(),
    )


async def test_funnel_counts_learners_at_each_stage(db_session: AsyncSession):
    funnel = runpy.run_path(str(SCRIPT))
    catalog = get_curriculum_catalog()
    by_phase: dict[int, list] = {}
    for requirement_uuid, order in catalog.phase_order_by_requirement_uuid.items():
        by_phase.setdefault(order, []).append(requirement_uuid)
    names = {phase.order: phase.name for phase in catalog.phases}
    orders_with_reqs = sorted(by_phase)
    two_part = max(orders_with_reqs, key=lambda order: len(by_phase[order]))
    first = next(order for order in orders_with_reqs if len(by_phase[order]) == 1)
    failed_uuid = by_phase[two_part][0]

    db_session.add_all(
        [
            User(
                id=1,
                github_username="grad",
                created_at=datetime(2025, 3, 1, tzinfo=UTC),
            ),
            User(
                id=2,
                github_username="stuck",
                created_at=datetime(2026, 3, 1, tzinfo=UTC),
            ),
            User(
                id=3,
                github_username="idle",
                created_at=datetime(2026, 3, 1, tzinfo=UTC),
            ),
        ]
    )
    await db_session.flush()
    db_session.add_all(
        [
            _attempt(1, uuid, "succeeded")
            for uuids in by_phase.values()
            for uuid in uuids
        ]
        + [
            _attempt(2, by_phase[first][0], "succeeded"),
            *[
                _attempt(2, uuid, "succeeded")
                for uuid in by_phase[two_part]
                if uuid != failed_uuid
            ],
            _attempt(2, failed_uuid, "failed"),
            _attempt(2, failed_uuid, "failed"),
        ]
    )
    await db_session.flush()

    rows = (await db_session.execute(text(funnel["funnel_sql"](catalog)))).mappings()
    funnel_rows = {(row["signup_year"], row["stage"]): row for row in rows}

    assert funnel_rows[("all", "Signed up")]["learners"] == 3
    assert funnel_rows[("all", "Submitted a verification")]["learners"] == 2
    assert funnel_rows[("all", "Passed a verification")]["learners"] == 2
    assert (
        funnel_rows[("all", f"Completed phase {first}: {names[first]}")]["learners"]
        == 2
    )
    two_part_stage = f"Completed phase {two_part}: {names[two_part]}"
    assert funnel_rows[("all", two_part_stage)]["learners"] == 1
    assert funnel_rows[("all", "Graduated")]["learners"] == 1
    assert funnel_rows[("all", "Graduated")]["pct_of_passed_one"] == 50
    assert funnel_rows[("2026", "Signed up")]["learners"] == 2
    assert funnel_rows[("2026", "Graduated")]["learners"] == 0
    assert funnel_rows[("2025", "Graduated")]["pct_of_signups"] == 100

    rows = (
        await db_session.execute(text(funnel["requirement_sql"](catalog)))
    ).mappings()
    slug = catalog.requirements_by_uuid[failed_uuid].slug
    stuck = next(row for row in rows if row["requirement_slug"] == slug)

    assert (stuck["tried"], stuck["passed"], stuck["not_yet_passed"]) == (2, 1, 1)
    assert stuck["avg_attempts_to_pass"] == 1
