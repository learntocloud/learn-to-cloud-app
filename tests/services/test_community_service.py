"""Integration tests for the public community payload."""

from datetime import date

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from learn_to_cloud.curriculum.catalog import get_curriculum_catalog
from learn_to_cloud.curriculum.reads import get_requirement_counts_by_phase
from learn_to_cloud.models import (
    PageViewDimension,
    User,
    VerificationAttempt,
    utcnow,
)
from learn_to_cloud.repositories.site_traffic_repository import (
    PageViewCount,
    SiteTrafficRepository,
)
from learn_to_cloud.services.community_service import get_community_page_data

pytestmark = [pytest.mark.integration, pytest.mark.asyncio]


async def _complete_phase(
    db: AsyncSession,
    *,
    user_id: int,
    phase_order: int,
) -> None:
    catalog = get_curriculum_catalog()
    requirement_uuids = [
        requirement_uuid
        for requirement_uuid, order in catalog.phase_order_by_requirement_uuid.items()
        if order == phase_order
    ]
    for requirement_uuid in requirement_uuids:
        db.add(
            VerificationAttempt(
                user_id=user_id,
                requirement_uuid=requirement_uuid,
                snapshot_source="reconstructed",
                submission_value_kind="text",
                submitted_value="historical verification",
                outcome="succeeded",
                completed_at=utcnow(),
            )
        )
    await db.flush()


async def test_graduates_are_full_curriculum_completers(
    db_session: AsyncSession,
) -> None:
    counts = get_requirement_counts_by_phase()
    catalog = get_curriculum_catalog()
    completable = sorted(
        phase.order
        for phase in catalog.phases
        if phase.required_for_graduation and counts[phase.order] > 0
    )
    db_session.add_all(
        [
            User(
                id=60001,
                github_username="grad",
                display_name="Private profile sentinel",
            ),
            User(id=60002, github_username="partial"),
        ]
    )
    await db_session.flush()

    for order in completable:
        await _complete_phase(db_session, user_id=60001, phase_order=order)
    await _complete_phase(db_session, user_id=60002, phase_order=completable[0])

    community = await get_community_page_data(db_session)

    assert [member.github_username for member in community.graduates] == ["grad"]
    assert community.graduates[0].model_dump() == {
        "github_username": "grad",
        "avatar_url": None,
    }


async def test_activity_uses_authoritative_attempts_and_current_phase_mapping(
    db_session: AsyncSession,
) -> None:
    counts = get_requirement_counts_by_phase()
    first_completable = min(order for order, count in counts.items() if count > 0)
    db_session.add(User(id=60003, github_username="activity"))
    await db_session.flush()
    await _complete_phase(db_session, user_id=60003, phase_order=first_completable)

    community = await get_community_page_data(db_session)

    assert community.activity.active_learners == 1
    assert community.activity.attempts == counts[first_completable]
    assert community.activity.projects_verified == counts[first_completable]
    assert len(community.phase_activity) == 1
    assert community.phase_activity[0].phase_order == first_completable


async def test_community_page_data_includes_site_traffic_summary(
    db_session: AsyncSession,
) -> None:
    day = date(2026, 12, 14)
    repo = SiteTrafficRepository(db_session)
    await repo.replace_days(
        [day],
        [
            PageViewCount(day, PageViewDimension.TOTAL, "", 420),
            PageViewCount(day, PageViewDimension.PAGE, "Home - Learn to Cloud", 200),
            PageViewCount(day, PageViewDimension.COUNTRY, "Canada", 150),
            PageViewCount(day, PageViewDimension.REFERRER, "learntocloud.guide", 90),
            PageViewCount(day, PageViewDimension.REFERRER, "github.com", 60),
        ],
    )

    community = await get_community_page_data(db_session)

    assert community.traffic is not None
    assert community.traffic.has_data is True
    assert community.traffic.current_month_label == "December 2026"
    assert community.traffic.current_month_page_views == 420
    assert [p.label for p in community.traffic.top_pages] == ["Home"]
    assert [c.label for c in community.traffic.top_countries] == ["Canada"]
    assert [r.label for r in community.traffic.top_referrers] == ["github.com"]
