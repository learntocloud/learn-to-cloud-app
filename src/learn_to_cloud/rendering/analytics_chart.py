"""Server-rendered SVG geometry for the public daily page-views chart."""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from learn_to_cloud.schemas.community import DailyTrafficPoint

CHART_WIDTH = 640
CHART_HEIGHT = 240
PLOT_LEFT = 48
PLOT_RIGHT = 628
PLOT_TOP = 16
PLOT_BOTTOM = 204
PLOT_WIDTH = PLOT_RIGHT - PLOT_LEFT
PLOT_HEIGHT = PLOT_BOTTOM - PLOT_TOP
GRID_STEPS = 4


@dataclass(frozen=True, slots=True)
class ChartGridLine:
    """One horizontal reference line and its Y-axis label."""

    y: float
    label: str


@dataclass(frozen=True, slots=True)
class ChartBar:
    """One day's bar and hover target in the daily page-views chart."""

    day: int
    label: str
    page_views: int | None
    x: float
    y: float
    width: float
    height: float
    hit_x: float
    hit_width: float
    center_x: float
    show_tick: bool


@dataclass(frozen=True, slots=True)
class DailyTrafficChart:
    """Precomputed SVG layout for one month of daily page views."""

    width: int
    height: int
    plot_left: int
    plot_right: int
    plot_top: int
    plot_bottom: int
    ceiling: int
    grid_lines: list[ChartGridLine]
    bars: list[ChartBar]


def nice_ceiling(max_value: int) -> int:
    """Round a positive chart maximum up to a clean 4-step axis ceiling."""
    if max_value <= 0:
        return 4
    magnitude = 10 ** math.floor(math.log10(max_value))
    for multiplier in (1, 1.2, 1.6, 2, 2.4, 3, 4, 5, 6, 8, 10):
        candidate = int(math.ceil(multiplier * magnitude))
        if candidate >= max_value and candidate % GRID_STEPS == 0:
            return candidate
    return int(math.ceil(max_value / GRID_STEPS) * GRID_STEPS)


def _format_axis_label(value: int) -> str:
    if value >= 1000 and value % 1000 == 0:
        return f"{value // 1000}k"
    if value >= 1000:
        return f"{value / 1000:.1f}k"
    return str(value)


def build_daily_traffic_chart(
    points: Sequence[DailyTrafficPoint],
) -> DailyTrafficChart:
    """Compute SVG bar and axis geometry for one month of daily points."""
    recorded_values = [p.page_views for p in points if p.page_views is not None]
    ceiling = nice_ceiling(max(recorded_values, default=0))

    grid_lines = [
        ChartGridLine(
            y=round(PLOT_BOTTOM - (step / GRID_STEPS) * PLOT_HEIGHT, 2),
            label=_format_axis_label(int(ceiling * step / GRID_STEPS)),
        )
        for step in range(GRID_STEPS + 1)
    ]

    total_days = len(points)
    bars: list[ChartBar] = []
    if total_days > 0:
        slot = PLOT_WIDTH / total_days
        bar_width = round(max(slot * 0.62, 2.0), 2)
        bar_offset = (slot - bar_width) / 2
        tick_days = {1, 5, 10, 15, 20, 25, total_days}

        for index, point in enumerate(points):
            hit_x = round(PLOT_LEFT + index * slot, 2)
            x = round(hit_x + bar_offset, 2)
            center_x = round(hit_x + slot / 2, 2)
            if point.page_views is None or point.page_views <= 0:
                height = 0.0
                y = float(PLOT_BOTTOM)
            else:
                height = round(max((point.page_views / ceiling) * PLOT_HEIGHT, 2.0), 2)
                y = round(PLOT_BOTTOM - height, 2)
            bars.append(
                ChartBar(
                    day=point.day,
                    label=point.label,
                    page_views=point.page_views,
                    x=x,
                    y=y,
                    width=bar_width,
                    height=height,
                    hit_x=hit_x,
                    hit_width=round(slot, 2),
                    center_x=center_x,
                    show_tick=point.day in tick_days,
                )
            )

    return DailyTrafficChart(
        width=CHART_WIDTH,
        height=CHART_HEIGHT,
        plot_left=PLOT_LEFT,
        plot_right=PLOT_RIGHT,
        plot_top=PLOT_TOP,
        plot_bottom=PLOT_BOTTOM,
        ceiling=ceiling,
        grid_lines=grid_lines,
        bars=bars,
    )
