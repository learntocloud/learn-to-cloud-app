"""Copy daily page-view totals from frontend Application Insights into Postgres.

Postgres keeps the history after Log Analytics retention deletes raw telemetry.
"""

import asyncio
import logging
from datetime import date, datetime, timedelta
from typing import Any

import httpx2
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from learn_to_cloud.core.azure_auth import get_token
from learn_to_cloud.core.config import SiteTrafficConfig
from learn_to_cloud.models import PageViewDimension, utcnow
from learn_to_cloud.repositories.site_traffic_repository import (
    PageViewCount,
    SiteTrafficRepository,
)

logger = logging.getLogger(__name__)

LOG_ANALYTICS_URL = "https://api.loganalytics.io/v1"
LOG_ANALYTICS_SCOPE = "https://api.loganalytics.io/.default"
TOP_VALUES_PER_DAY = 100
MAX_VALUE_LENGTH = 200

# itemCount restores sampled page views; the browser SDK may sample.
_QUERY = """
let start = datetime({start});
let end = datetime({end});
let traffic = pageViews
    | where timestamp >= start and timestamp < end
    | extend day = startofday(timestamp), weight = toint(coalesce(itemCount, 1));
let ranked = (T: (day: datetime, value: string, page_views: long)) {{
    T
    | order by day asc, page_views desc, value asc
    | extend rank = row_number(1, prev(day) != day)
    | where rank <= {top}
    | project-away rank
}};
union
    (traffic
        | summarize page_views = sum(weight) by day
        | extend dimension = "total", value = ""),
    (traffic
        | summarize page_views = sum(weight) by day,
            value = substring(name, 0, {length})
        | invoke ranked()
        | extend dimension = "page"),
    (traffic
        | summarize page_views = sum(weight) by day,
            value = substring(client_CountryOrRegion, 0, {length})
        | invoke ranked()
        | extend dimension = "country"),
    (traffic
        | summarize page_views = sum(weight) by day,
            value = substring(
                tostring(parse_url(tostring(customDimensions.refUri)).Host),
                0, {length})
        | invoke ranked()
        | extend dimension = "referrer")
| project day, dimension, value, page_views
"""


class SiteTrafficQueryError(RuntimeError):
    """Log Analytics returned a response the job cannot use."""


def days_to_copy(
    today: date, stored: set[date], config: SiteTrafficConfig
) -> list[date]:
    """Recent days plus missing days, never today and never near retention."""
    latest = today - timedelta(days=1)
    refresh = {latest - timedelta(days=i) for i in range(config.refresh_days)}
    window = {latest - timedelta(days=i) for i in range(config.backfill_days)}
    return sorted(refresh | (window - stored))


def build_query(start: date, end: date) -> str:
    """Build the KQL query for the half-open range [start, end)."""
    return _QUERY.format(
        start=start.isoformat(),
        end=end.isoformat(),
        top=TOP_VALUES_PER_DAY,
        length=MAX_VALUE_LENGTH,
    )


def parse_counts(payload: Any) -> list[PageViewCount]:
    """Turn a Log Analytics query response into page-view counts."""
    try:
        table = payload["tables"][0]
        columns = [column["name"] for column in table["columns"]]
        if columns != ["day", "dimension", "value", "page_views"]:
            raise SiteTrafficQueryError("Unexpected Log Analytics columns.")
        return [
            PageViewCount(
                day=datetime.fromisoformat(day).date(),
                dimension=PageViewDimension(dimension),
                value=value or "",
                page_views=max(int(page_views), 0),
            )
            for day, dimension, value, page_views in table["rows"]
        ]
    except SiteTrafficQueryError:
        raise
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise SiteTrafficQueryError("Malformed Log Analytics response.") from exc


async def query_page_views(
    config: SiteTrafficConfig, start: date, end: date
) -> list[PageViewCount]:
    """Read page-view counts for the half-open range [start, end)."""
    token = await get_token(LOG_ANALYTICS_SCOPE)
    async with httpx2.AsyncClient(timeout=config.query_timeout_seconds) as client:
        response = await client.post(
            f"{LOG_ANALYTICS_URL}{config.application_insights_resource_id}/query",
            headers={"Authorization": f"Bearer {token}"},
            json={"query": build_query(start, end)},
        )
    response.raise_for_status()
    return parse_counts(response.json())


async def copy_site_traffic(
    session_maker: async_sessionmaker[AsyncSession], config: SiteTrafficConfig
) -> int:
    """Copy missing and recent days; return the number of days written."""
    today = utcnow().date()
    async with session_maker() as db:
        repository = SiteTrafficRepository(db)
        if not await repository.try_lock():
            return 0
        oldest = today - timedelta(days=config.backfill_days)
        stored = await repository.days_with_totals(oldest, today)
        wanted = days_to_copy(today, stored, config)
        start, end = wanted[0], wanted[-1] + timedelta(days=1)
        days = [start + timedelta(days=i) for i in range((end - start).days)]
        counts = await query_page_views(config, start, end)
        counts = [count for count in counts if start <= count.day < end]
        # A total row marks the day as copied, even when nobody visited.
        totals = {c.day for c in counts if c.dimension is PageViewDimension.TOTAL}
        counts += [
            PageViewCount(day, PageViewDimension.TOTAL, "", 0)
            for day in days
            if day not in totals
        ]
        await repository.replace_days(days, counts)
        await db.commit()
    logger.info(
        "site_traffic.copied",
        extra={"site_traffic.days": len(days), "site_traffic.rows": len(counts)},
    )
    return len(days)


async def run_site_traffic_job(
    session_maker: async_sessionmaker[AsyncSession], config: SiteTrafficConfig
) -> None:
    """Copy page-view history on a fixed interval; failures wait for the next run."""
    while True:
        try:
            await copy_site_traffic(session_maker, config)
        except Exception as exc:
            logger.error(
                "site_traffic.copy_failed", extra={"error.type": type(exc).__name__}
            )
        await asyncio.sleep(config.refresh_interval_seconds)
