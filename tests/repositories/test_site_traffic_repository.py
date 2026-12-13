"""Daily page-view history storage against real PostgreSQL."""

from datetime import date

import pytest
from sqlalchemy import select

from learn_to_cloud.models import DailyPageViews, PageViewDimension
from learn_to_cloud.repositories.site_traffic_repository import (
    PageViewCount,
    SiteTrafficRepository,
)

pytestmark = pytest.mark.integration

DAY_1 = date(2026, 1, 1)
DAY_2 = date(2026, 1, 2)
TOTAL = PageViewDimension.TOTAL
PAGE = PageViewDimension.PAGE


async def stored_rows(db):
    rows = await db.execute(
        select(
            DailyPageViews.day,
            DailyPageViews.dimension,
            DailyPageViews.value,
            DailyPageViews.page_views,
        ).order_by(DailyPageViews.day, DailyPageViews.dimension, DailyPageViews.value)
    )
    return [tuple(row) for row in rows]


async def test_replace_days_rewrites_only_the_given_days(db_session):
    repo = SiteTrafficRepository(db_session)
    await repo.replace_days(
        [DAY_1, DAY_2],
        [
            PageViewCount(DAY_1, TOTAL, "", 10),
            PageViewCount(DAY_1, PAGE, "Home", 10),
            PageViewCount(DAY_2, TOTAL, "", 5),
        ],
    )

    await repo.replace_days([DAY_1], [PageViewCount(DAY_1, TOTAL, "", 12)])

    assert await stored_rows(db_session) == [
        (DAY_1, "total", "", 12),
        (DAY_2, "total", "", 5),
    ]
    assert await repo.days_with_totals(DAY_2, DAY_2) == {DAY_2}


async def test_replace_days_rejects_counts_outside_the_given_days(db_session):
    repo = SiteTrafficRepository(db_session)
    with pytest.raises(ValueError, match="replaced day"):
        await repo.replace_days([DAY_1], [PageViewCount(DAY_2, TOTAL, "", 1)])
    assert await stored_rows(db_session) == []
