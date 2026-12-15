"""Assemble public site traffic summaries from stored daily page views."""

import calendar
from collections.abc import Sequence
from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from learn_to_cloud.models import PageViewDimension
from learn_to_cloud.repositories.site_traffic_repository import SiteTrafficRepository
from learn_to_cloud.schemas.community import (
    DailyTrafficPoint,
    MonthlyTrafficSummary,
    SiteTrafficSummary,
    TrafficBreakdownItem,
    YearlyTrafficArchive,
)

BREAKDOWN_WINDOW_DAYS = 30
BREAKDOWN_LIMIT = 10
SELF_REFERRER_HOSTS = ("learntocloud.guide", "www.learntocloud.guide")
_PAGE_TITLE_SUFFIX = " - Learn to Cloud"


def _previous_month(year: int, month: int) -> tuple[int, int]:
    if month == 1:
        return (year - 1, 12)
    return (year, month - 1)


def _clean_page_label(title: str) -> str:
    cleaned = title.strip()
    if cleaned.endswith(_PAGE_TITLE_SUFFIX) and len(cleaned) > len(_PAGE_TITLE_SUFFIX):
        return cleaned.removesuffix(_PAGE_TITLE_SUFFIX).strip()
    return cleaned


def _build_page_breakdown(
    rows: Sequence[tuple[str, int]],
    total_views: int,
    *,
    limit: int = BREAKDOWN_LIMIT,
) -> list[TrafficBreakdownItem]:
    """Strip the repeated site suffix and merge any identical display labels."""
    totals_by_label: dict[str, int] = {}
    for raw_label, views in rows:
        label = _clean_page_label(raw_label)
        if not label or views <= 0:
            continue
        totals_by_label[label] = totals_by_label.get(label, 0) + views
    ranked = sorted(
        totals_by_label.items(),
        key=lambda item: (-item[1], item[0].lower()),
    )[:limit]
    return _to_breakdown_items(ranked, total_views)


def _to_breakdown_items(
    rows: Sequence[tuple[str, int]], total_views: int
) -> list[TrafficBreakdownItem]:
    denominator = total_views if total_views > 0 else sum(v for _, v in rows)
    items: list[TrafficBreakdownItem] = []
    for label, views in rows:
        if not label or views <= 0:
            continue
        share = round((views / denominator) * 100, 1) if denominator > 0 else 0.0
        items.append(
            TrafficBreakdownItem(
                label=label,
                page_views=views,
                share_percent=share,
            )
        )
    return items


def build_site_traffic_summary(
    daily_totals: Sequence[tuple[date, int]],
    *,
    page_rows: Sequence[tuple[str, int]] = (),
    country_rows: Sequence[tuple[str, int]] = (),
    referrer_rows: Sequence[tuple[str, int]] = (),
    breakdown_window_days: int = BREAKDOWN_WINDOW_DAYS,
    breakdown_limit: int = BREAKDOWN_LIMIT,
) -> SiteTrafficSummary:
    """Build daily, monthly, and dimensional summaries from stored page views."""
    if not daily_totals:
        return SiteTrafficSummary(has_data=False)

    ordered = sorted(daily_totals, key=lambda item: item[0])
    totals_by_day = dict(ordered)
    first_day = ordered[0][0]
    last_day = ordered[-1][0]
    total_page_views = sum(views for _, views in ordered)

    active_year, active_month = last_day.year, last_day.month
    days_in_active_month = calendar.monthrange(active_year, active_month)[1]
    month_abbr = calendar.month_abbr[active_month]
    current_month_label = f"{calendar.month_name[active_month]} {active_year}"

    daily_points: list[DailyTrafficPoint] = []
    current_month_page_views = 0
    current_month_days_recorded = 0
    for day_num in range(1, days_in_active_month + 1):
        current = date(active_year, active_month, day_num)
        views = totals_by_day.get(current)
        if views is not None:
            current_month_page_views += views
            current_month_days_recorded += 1
        daily_points.append(
            DailyTrafficPoint(
                day=day_num,
                iso_date=current.isoformat(),
                label=f"{month_abbr} {day_num:02d}",
                page_views=views,
            )
        )
    current_month_daily_average = (
        round(current_month_page_views / current_month_days_recorded)
        if current_month_days_recorded
        else 0
    )

    monthly_buckets: dict[tuple[int, int], tuple[int, int]] = {}
    for day, views in ordered:
        key = (day.year, day.month)
        prev_views, prev_days = monthly_buckets.get(key, (0, 0))
        monthly_buckets[key] = (prev_views + views, prev_days + 1)

    archive_by_year: dict[int, list[MonthlyTrafficSummary]] = {}
    for year, month in sorted(monthly_buckets.keys(), reverse=True):
        if (year, month) == (active_year, active_month):
            continue
        views, days_recorded = monthly_buckets[(year, month)]
        days_in_month = calendar.monthrange(year, month)[1]
        is_partial = days_recorded < days_in_month

        change_percent: float | None = None
        if not is_partial:
            prev_key = _previous_month(year, month)
            prev_bucket = monthly_buckets.get(prev_key)
            if prev_bucket is not None:
                prev_views, prev_days = prev_bucket
                prev_days_in_month = calendar.monthrange(*prev_key)[1]
                if prev_days >= prev_days_in_month and prev_views > 0:
                    change_percent = round(((views - prev_views) / prev_views) * 100, 1)

        archive_by_year.setdefault(year, []).append(
            MonthlyTrafficSummary(
                year=year,
                month=month,
                label=calendar.month_name[month],
                page_views=views,
                days_recorded=days_recorded,
                days_in_month=days_in_month,
                is_partial=is_partial,
                change_percent=change_percent,
            )
        )

    yearly_archive = [
        YearlyTrafficArchive(
            year=year,
            total_page_views=sum(item.page_views for item in months),
            months=months,
        )
        for year, months in sorted(archive_by_year.items(), reverse=True)
    ]

    window_start = max(first_day, last_day - timedelta(days=breakdown_window_days - 1))
    window_days = [views for day, views in ordered if window_start <= day <= last_day]
    window_total = sum(window_days)

    return SiteTrafficSummary(
        has_data=True,
        current_month_label=current_month_label,
        current_month_page_views=current_month_page_views,
        current_month_daily_average=current_month_daily_average,
        current_month_days_recorded=current_month_days_recorded,
        total_page_views=total_page_views,
        first_day=first_day,
        last_day=last_day,
        daily_points=daily_points,
        yearly_archive=yearly_archive,
        breakdown_days=len(window_days),
        top_pages=_build_page_breakdown(page_rows, window_total, limit=breakdown_limit),
        top_countries=_to_breakdown_items(
            list(country_rows)[:breakdown_limit], window_total
        ),
        top_referrers=_to_breakdown_items(
            list(referrer_rows)[:breakdown_limit], window_total
        ),
    )


async def get_site_traffic_summary(db: AsyncSession) -> SiteTrafficSummary:
    """Load stored daily page-view totals and 30-day breakdowns from Postgres."""
    repository = SiteTrafficRepository(db)
    daily_totals = await repository.list_daily_totals()
    if not daily_totals:
        return SiteTrafficSummary(has_data=False)

    last_day = daily_totals[-1][0]
    window_start = last_day - timedelta(days=BREAKDOWN_WINDOW_DAYS - 1)
    # Fetch extra pages before stripping the site suffix so merged titles still fill 10.
    page_rows = await repository.top_values(
        PageViewDimension.PAGE,
        start=window_start,
        end=last_day,
        limit=BREAKDOWN_LIMIT * 2,
    )
    country_rows = await repository.top_values(
        PageViewDimension.COUNTRY,
        start=window_start,
        end=last_day,
        limit=BREAKDOWN_LIMIT,
    )
    referrer_rows = await repository.top_values(
        PageViewDimension.REFERRER,
        start=window_start,
        end=last_day,
        limit=BREAKDOWN_LIMIT,
        exclude_values=SELF_REFERRER_HOSTS,
    )
    return build_site_traffic_summary(
        daily_totals,
        page_rows=page_rows,
        country_rows=country_rows,
        referrer_rows=referrer_rows,
    )
