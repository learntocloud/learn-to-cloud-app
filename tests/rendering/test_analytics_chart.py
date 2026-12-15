"""Unit tests for the SVG daily page-views chart geometry."""

import pytest

from learn_to_cloud.rendering.analytics_chart import (
    build_daily_traffic_chart,
    nice_ceiling,
)
from learn_to_cloud.schemas.community import DailyTrafficPoint

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("raw_max", "expected"),
    [
        (0, 4),
        (1, 4),
        (95, 100),
        (1450, 1600),
        (2100, 2400),
        (9800, 10000),
    ],
)
def test_nice_ceiling_rounds_to_four_step_axis_bound(
    raw_max: int, expected: int
) -> None:
    assert nice_ceiling(raw_max) == expected
    assert nice_ceiling(raw_max) % 4 == 0


def test_build_daily_traffic_chart_handles_recorded_zero_and_missing_days() -> None:
    points = [
        DailyTrafficPoint(
            day=1, iso_date="2026-12-01", label="Dec 01", page_views=1200
        ),
        DailyTrafficPoint(day=2, iso_date="2026-12-02", label="Dec 02", page_views=0),
        DailyTrafficPoint(
            day=3, iso_date="2026-12-03", label="Dec 03", page_views=None
        ),
    ]

    chart = build_daily_traffic_chart(points)

    assert chart.ceiling == 1200
    assert [line.label for line in chart.grid_lines] == [
        "0",
        "300",
        "600",
        "900",
        "1.2k",
    ]
    assert chart.bars[0].height == chart.plot_bottom - chart.plot_top
    assert chart.bars[0].show_tick is True
    assert chart.bars[1].height == 0.0
    assert chart.bars[2].page_views is None
    assert chart.bars[2].height == 0.0
    assert chart.bars[2].show_tick is True
