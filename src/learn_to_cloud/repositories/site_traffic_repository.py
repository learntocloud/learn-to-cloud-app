"""Daily page-view and reading history; callers own transaction completion."""

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from datetime import date

from sqlalchemy import delete, func, insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from learn_to_cloud.models import (
    DailyPageReads,
    DailyPageViews,
    PageViewDimension,
    utcnow,
)

SITE_TRAFFIC_LOCK_KEY = "site_traffic_copy"


@dataclass(frozen=True, slots=True)
class PageViewCount:
    """One aggregated row from the telemetry source."""

    day: date
    dimension: PageViewDimension
    value: str
    page_views: int


@dataclass(frozen=True, slots=True)
class PageReadCount:
    """Reading time for one day, overall when ``page`` is empty."""

    day: date
    page: str
    reads: int
    finished_reads: int
    active_seconds: int
    median_active_seconds: int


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

    async def replace_read_days(
        self, days: Iterable[date], reads: Iterable[PageReadCount]
    ) -> None:
        """Replace every reading row for the given days with the given rows."""
        days = sorted(set(days))
        if not days:
            return
        now = utcnow()
        rows = [
            {
                "day": read.day,
                "page": read.page,
                "reads": read.reads,
                "finished_reads": read.finished_reads,
                "active_seconds": read.active_seconds,
                "median_active_seconds": read.median_active_seconds,
                "updated_at": now,
            }
            for read in reads
        ]
        if any(row["day"] not in days for row in rows):
            raise ValueError("Every reading row must belong to a replaced day.")
        await self.db.execute(
            delete(DailyPageReads).where(DailyPageReads.day.in_(days))
        )
        if rows:
            await self.db.execute(insert(DailyPageReads), rows)

    async def list_daily_totals(self) -> list[tuple[date, int]]:
        """Return all stored daily total page views ordered by day."""
        rows = await self.db.execute(
            select(DailyPageViews.day, DailyPageViews.page_views)
            .where(DailyPageViews.dimension == PageViewDimension.TOTAL)
            .order_by(DailyPageViews.day.asc())
        )
        return [(day, int(page_views)) for day, page_views in rows]

    async def top_values(
        self,
        dimension: PageViewDimension,
        *,
        start: date,
        end: date,
        limit: int = 10,
        exclude_values: Collection[str] = (),
    ) -> list[tuple[str, int]]:
        """Return top non-empty dimension values by page views in [start, end]."""
        total = func.sum(DailyPageViews.page_views).label("total_views")
        stmt = (
            select(DailyPageViews.value, total)
            .where(
                DailyPageViews.dimension == dimension,
                DailyPageViews.day >= start,
                DailyPageViews.day <= end,
                DailyPageViews.value != "",
            )
            .group_by(DailyPageViews.value)
            .order_by(total.desc(), DailyPageViews.value.asc())
            .limit(limit)
        )
        excluded = [value.lower() for value in exclude_values if value]
        if excluded:
            stmt = stmt.where(~func.lower(DailyPageViews.value).in_(excluded))
        rows = await self.db.execute(stmt)
        return [(value, int(page_views)) for value, page_views in rows]
