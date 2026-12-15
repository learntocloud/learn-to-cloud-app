"""Unit tests for site traffic summary aggregation."""

import calendar
from datetime import date

import pytest

from learn_to_cloud.services.site_traffic_summary import build_site_traffic_summary

pytestmark = pytest.mark.unit


def _month_days(year: int, month: int, views_per_day: int) -> list[tuple[date, int]]:
    days_in_month = calendar.monthrange(year, month)[1]
    return [
        (date(year, month, day), views_per_day) for day in range(1, days_in_month + 1)
    ]


def test_empty_totals_returns_no_data() -> None:
    summary = build_site_traffic_summary([])

    assert summary.has_data is False
    assert summary.daily_points == []
    assert summary.yearly_archive == []


def test_builds_active_month_series_and_yearly_archive_with_partial_rules() -> None:
    # Partial Oct (10 days), full Nov (3000), full Dec (4650), partial Jan (active).
    totals = [
        *[(date(2026, 10, day), 50) for day in range(22, 32)],
        *_month_days(2026, 11, 100),
        *_month_days(2026, 12, 150),
        (date(2027, 1, 1), 200),
        (date(2027, 1, 2), 250),
        (date(2027, 1, 4), 150),
    ]

    summary = build_site_traffic_summary(totals)

    assert summary.has_data is True
    assert summary.current_month_label == "January 2027"
    assert summary.current_month_page_views == 600
    assert summary.current_month_days_recorded == 3
    assert summary.current_month_daily_average == 200
    assert summary.first_day == date(2026, 10, 22)
    assert summary.last_day == date(2027, 1, 4)
    assert len(summary.daily_points) == 31
    assert summary.daily_points[0].page_views == 200
    assert summary.daily_points[2].page_views is None
    assert summary.daily_points[3].page_views == 150
    assert summary.daily_points[-1].page_views is None

    # Active month (Jan 2027) is excluded from archive; 2026 holds Dec, Nov, Oct.
    assert [group.year for group in summary.yearly_archive] == [2026]
    months = summary.yearly_archive[0].months
    assert [m.label for m in months] == ["December", "November", "October"]

    dec, nov, oct_ = months
    assert dec.is_partial is False
    assert dec.change_percent == 55.0  # (4650 - 3000) / 3000
    # Nov is complete, but Oct is partial -> no change percent.
    assert nov.is_partial is False
    assert nov.change_percent is None
    assert oct_.is_partial is True
    assert oct_.days_recorded == 10
    assert oct_.days_in_month == 31
    assert oct_.change_percent is None


def test_cross_year_month_over_month_change_percent() -> None:
    totals = [
        *_month_days(2026, 12, 100),  # 3100
        *_month_days(2027, 1, 200),  # 6200
        (date(2027, 2, 1), 50),  # active month
    ]

    summary = build_site_traffic_summary(totals)

    assert [group.year for group in summary.yearly_archive] == [2027, 2026]
    jan_2027 = summary.yearly_archive[0].months[0]
    assert jan_2027.label == "January"
    assert jan_2027.change_percent == 100.0


def test_page_breakdown_strips_site_suffix_and_merges_duplicates() -> None:
    totals = [(date(2026, 12, 1), 1000)]
    summary = build_site_traffic_summary(
        totals,
        page_rows=[
            ("Starting from Zero - Learn to Cloud", 300),
            ("Starting from Zero", 100),
            ("Learn to Cloud", 250),
        ],
        country_rows=[("India", 400)],
        referrer_rows=[("github.com", 120)],
    )

    assert [(p.label, p.page_views, p.share_percent) for p in summary.top_pages] == [
        ("Starting from Zero", 400, 40.0),
        ("Learn to Cloud", 250, 25.0),
    ]
    assert summary.top_countries[0].label == "India"
    assert summary.top_referrers[0].label == "github.com"
