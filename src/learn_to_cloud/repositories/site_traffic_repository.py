"""Daily page-view history; callers own transaction completion."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from sqlalchemy import delete, insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from learn_to_cloud.models import DailyPageViews, PageViewDimension, utcnow

SITE_TRAFFIC_LOCK_KEY = "site_traffic_copy"


@dataclass(frozen=True, slots=True)
class PageViewCount:
    """One aggregated row from the telemetry source."""

    day: date
    dimension: PageViewDimension
    value: str
    page_views: int


class SiteTrafficRepository:
    """Store complete days of page-view counts."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def try_lock(self) -> bool:
        """Take a transaction-scoped lock; False means another replica holds it."""
        return bool(
            await self.db.scalar(
                text("SELECT pg_try_advisory_xact_lock(hashtextextended(:key, 0))"),
                {"key": SITE_TRAFFIC_LOCK_KEY},
            )
        )

    async def days_with_totals(self, start: date, end: date) -> set[date]:
        """Return stored days in the inclusive range."""
        rows = await self.db.scalars(
            select(DailyPageViews.day).where(
                DailyPageViews.dimension == PageViewDimension.TOTAL,
                DailyPageViews.day >= start,
                DailyPageViews.day <= end,
            )
        )
        return set(rows)

    async def replace_days(
        self, days: Iterable[date], counts: Iterable[PageViewCount]
    ) -> None:
        """Replace every row for the given days with the given counts."""
        days = sorted(set(days))
        if not days:
            return
        now = utcnow()
        rows = [
            {
                "day": count.day,
                "dimension": count.dimension.value,
                "value": count.value,
                "page_views": count.page_views,
                "updated_at": now,
            }
            for count in counts
        ]
        if any(row["day"] not in days for row in rows):
            raise ValueError("Every page-view count must belong to a replaced day.")
        await self.db.execute(
            delete(DailyPageViews).where(DailyPageViews.day.in_(days))
        )
        if rows:
            await self.db.execute(insert(DailyPageViews), rows)
