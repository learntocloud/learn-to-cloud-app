"""Page-view history copy planning, parsing, and storage."""

from datetime import UTC, date, datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from learn_to_cloud.core.config import SiteTrafficConfig
from learn_to_cloud.models import DailyPageViews, PageViewDimension
from learn_to_cloud.repositories.site_traffic_repository import PageViewCount
from learn_to_cloud.services import site_traffic_service as service

TODAY = date(2026, 3, 31)
CONFIG = SiteTrafficConfig(
    application_insights_resource_id="/subscriptions/x/resourceGroups/rg/providers/"
    "microsoft.insights/components/appi",
    refresh_days=2,
    backfill_days=5,
)


def days_ago(count: int) -> date:
    return TODAY - timedelta(days=count)


@pytest.mark.unit
def test_days_to_copy_refreshes_recent_days_and_fills_missing_ones():
    stored = {days_ago(1), days_ago(2), days_ago(3), days_ago(5)}

    assert service.days_to_copy(TODAY, stored, CONFIG) == [
        days_ago(4),
        days_ago(2),
        days_ago(1),
    ]


@pytest.mark.unit
def test_days_to_copy_never_reaches_today_or_past_the_backfill_window():
    days = service.days_to_copy(TODAY, set(), CONFIG)

    assert days == [days_ago(i) for i in range(5, 0, -1)]


@pytest.mark.unit
def test_parse_counts_reads_log_analytics_rows():
    payload = {
        "tables": [
            {
                "columns": [
                    {"name": "day"},
                    {"name": "dimension"},
                    {"name": "value"},
                    {"name": "page_views"},
                ],
                "rows": [
                    ["2026-03-30T00:00:00Z", "total", "", 12],
                    ["2026-03-30T00:00:00Z", "country", None, 3],
                ],
            }
        ]
    }

    assert service.parse_counts(payload) == [
        PageViewCount(days_ago(1), PageViewDimension.TOTAL, "", 12),
        PageViewCount(days_ago(1), PageViewDimension.COUNTRY, "", 3),
    ]


@pytest.mark.unit
@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"tables": [{"columns": [{"name": "day"}], "rows": []}]},
        {
            "tables": [
                {
                    "columns": [
                        {"name": "day"},
                        {"name": "dimension"},
                        {"name": "value"},
                        {"name": "page_views"},
                    ],
                    "rows": [["2026-03-30T00:00:00Z", "browser", "Edge", 1]],
                }
            ]
        },
    ],
)
def test_parse_counts_rejects_unexpected_responses(payload):
    with pytest.raises(service.SiteTrafficQueryError):
        service.parse_counts(payload)


@pytest.mark.unit
def test_site_traffic_config_rejects_values_outside_retention():
    with pytest.raises(ValueError):
        SiteTrafficConfig(backfill_days=90)
    with pytest.raises(ValueError):
        SiteTrafficConfig(refresh_days=5, backfill_days=4)
    with pytest.raises(ValueError):
        SiteTrafficConfig(application_insights_resource_id="appi-name")


@pytest.mark.integration
async def test_copy_site_traffic_stores_every_planned_day(db_session):
    sessions = async_sessionmaker(
        bind=db_session.bind, join_transaction_mode="create_savepoint"
    )
    counts = [
        PageViewCount(days_ago(1), PageViewDimension.TOTAL, "", 7),
        PageViewCount(days_ago(1), PageViewDimension.PAGE, "Home", 7),
        PageViewCount(TODAY, PageViewDimension.TOTAL, "", 99),
    ]
    query = AsyncMock(return_value=counts)
    now = datetime(2026, 3, 31, 12, tzinfo=UTC)

    with (
        patch.object(service, "utcnow", return_value=now),
        patch.object(service, "query_page_views", query),
    ):
        copied = await service.copy_site_traffic(sessions, CONFIG)

    assert copied == 5
    query.assert_awaited_once_with(CONFIG, days_ago(5), TODAY)
    rows = await db_session.execute(
        select(
            DailyPageViews.day, DailyPageViews.dimension, DailyPageViews.page_views
        ).order_by(DailyPageViews.day, DailyPageViews.dimension)
    )
    assert [tuple(row) for row in rows] == [
        (days_ago(5), "total", 0),
        (days_ago(4), "total", 0),
        (days_ago(3), "total", 0),
        (days_ago(2), "total", 0),
        (days_ago(1), "page", 7),
        (days_ago(1), "total", 7),
    ]


@pytest.mark.unit
async def test_job_keeps_running_after_a_failed_copy():
    copy = AsyncMock(side_effect=[RuntimeError("down"), 1])
    sleep = AsyncMock(side_effect=[None, StopAsyncIteration])

    with (
        patch.object(service, "copy_site_traffic", copy),
        patch.object(service.asyncio, "sleep", sleep),
        pytest.raises(StopAsyncIteration),
    ):
        await service.run_site_traffic_job(AsyncMock(), CONFIG)

    assert copy.await_count == 2
