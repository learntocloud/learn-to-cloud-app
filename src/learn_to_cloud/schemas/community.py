"""Public community and analytics page models."""

from datetime import date

from learn_to_cloud.schemas.base import FrozenModel


class CommunityMember(FrozenModel):
    """A learner shown publicly on the community page."""

    github_username: str
    avatar_url: str | None = None


class CommunityActivity(FrozenModel):
    """Recent verification activity across the current curriculum."""

    active_learners: int
    attempts: int
    projects_verified: int


class CommunityPhaseActivity(FrozenModel):
    """Recent verification activity for one curriculum phase."""

    phase_order: int
    label: str
    active_learners: int
    attempts: int
    projects_verified: int


class DailyTrafficPoint(FrozenModel):
    """One calendar day in the active month's daily page-view series."""

    day: int
    iso_date: str
    label: str
    page_views: int | None = None


class MonthlyTrafficSummary(FrozenModel):
    """Aggregated page views for one completed or partial historical month."""

    year: int
    month: int
    label: str
    page_views: int
    days_recorded: int
    days_in_month: int
    is_partial: bool
    change_percent: float | None = None


class YearlyTrafficArchive(FrozenModel):
    """Historical monthly page-view totals grouped under one calendar year."""

    year: int
    total_page_views: int
    months: list[MonthlyTrafficSummary]


class TrafficBreakdownItem(FrozenModel):
    """One ranked entry in a page, country, or referrer breakdown."""

    label: str
    page_views: int
    share_percent: float


class SiteTrafficSummary(FrozenModel):
    """Aggregated daily, monthly, and dimensional page-view statistics."""

    has_data: bool = False
    current_month_label: str = ""
    current_month_page_views: int = 0
    current_month_daily_average: int = 0
    current_month_days_recorded: int = 0
    total_page_views: int = 0
    first_day: date | None = None
    last_day: date | None = None
    daily_points: list[DailyTrafficPoint] = []
    yearly_archive: list[YearlyTrafficArchive] = []
    breakdown_days: int = 0
    top_pages: list[TrafficBreakdownItem] = []
    top_countries: list[TrafficBreakdownItem] = []
    top_referrers: list[TrafficBreakdownItem] = []


class CommunityPageData(FrozenModel):
    """Aggregate data shown on the public analytics page."""

    activity: CommunityActivity
    phase_activity: list[CommunityPhaseActivity]
    graduates: list[CommunityMember]
    traffic: SiteTrafficSummary | None = None
