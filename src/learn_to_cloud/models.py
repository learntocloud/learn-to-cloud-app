"""SQLAlchemy models for learner accounts and progress."""

from datetime import UTC, date, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    String,
    Text,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from learn_to_cloud.core.database import Base


def utcnow() -> datetime:
    """Return the current timezone-aware UTC time."""
    return datetime.now(UTC)


class TimestampMixin:
    """Add creation and update timestamps."""

    @declared_attr
    def created_at(cls) -> Mapped[datetime]:
        return mapped_column(DateTime(timezone=True), default=utcnow)

    @declared_attr
    def updated_at(cls) -> Mapped[datetime]:
        return mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class User(TimestampMixin, Base):
    """GitHub-authenticated learner."""

    __tablename__ = "users"
    __table_args__ = (Index("ix_users_github_username", "github_username"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    display_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    github_username: Mapped[str] = mapped_column(String(255), nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)


class AuthSession(Base):
    """Revocable authentication credential digest; never a bearer token."""

    __tablename__ = "auth_sessions"
    __table_args__ = (
        CheckConstraint(
            "octet_length(token_digest) = 32", name="ck_auth_sessions_digest_length"
        ),
        Index("ix_auth_sessions_user_id", "user_id"),
        Index("ix_auth_sessions_expires_at", "expires_at"),
        Index("ix_auth_sessions_last_seen_at", "last_seen_at"),
    )

    token_digest: Mapped[bytes] = mapped_column(LargeBinary, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SubmissionType(StrEnum):
    """Supported hands-on verification types."""

    PROFILE_README = "profile_readme"
    REPO_FORK = "repo_fork"
    CTF_TOKEN = "ctf_token"
    NETWORKING_TOKEN = "networking_token"
    JOURNAL_API_VERIFIER = "journal_api_verifier"
    DEPLOYED_API = "deployed_api"
    DEVOPS_VERIFICATION = "devops_verification"
    SECURITY_SCANNING = "security_scanning"
    CAREER_REFLECTION = "career_reflection"


class SubmissionValueKind(StrEnum):
    """Storage shape for a submitted verification value."""

    GITHUB_URL = "github_url"
    TOKEN = "token"
    DEPLOYED_URL = "deployed_url"
    TEXT = "text"


class VerificationAttemptOutcome(StrEnum):
    """Terminal result of a verification attempt."""

    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SERVER_ERROR = "server_error"
    CANCELLED = "cancelled"


class VerificationSnapshotSource(StrEnum):
    """Source of an attempt's requirement snapshot."""

    SUBMITTED = "submitted"
    RECONSTRUCTED = "reconstructed"


class LearnerStepCompletion(Base):
    """Record a learner completing a catalog step UUID."""

    # Unused since step checkboxes were removed. Kept so the table survives
    # the release that stops writing to it; a later migration drops it.

    __tablename__ = "learner_step_completions"

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    step_uuid: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
    )


class VerificationAttempt(TimestampMixin, Base):
    """One persisted verification attempt."""

    __tablename__ = "verification_attempts"
    __table_args__ = (
        CheckConstraint(
            "submission_value_kind IN ('github_url', 'token', 'deployed_url', 'text')",
            name="ck_verification_attempts_value_kind",
        ),
        CheckConstraint(
            "length(btrim(submitted_value)) > 0",
            name="ck_verification_attempts_submitted_value_nonempty",
        ),
        CheckConstraint(
            "outcome IS NULL OR outcome IN "
            "('succeeded', 'failed', 'server_error', 'cancelled')",
            name="ck_verification_attempts_outcome",
        ),
        CheckConstraint(
            "(outcome IS NULL) = (completed_at IS NULL)",
            name="ck_verification_attempts_outcome_completed_at",
        ),
        CheckConstraint(
            "snapshot_source IN ('submitted', 'reconstructed')",
            name="ck_verification_attempts_snapshot_source",
        ),
        CheckConstraint(
            "snapshot_source = 'reconstructed' OR ("
            "requirement_snapshot IS NOT NULL "
            "AND requirement_snapshot_hash IS NOT NULL)",
            name="ck_verification_attempts_submitted_snapshot_present",
        ),
        Index(
            "uq_verification_attempts_active_user_req",
            "user_id",
            "requirement_uuid",
            unique=True,
            postgresql_where=text("outcome IS NULL"),
        ),
        Index(
            "ix_verification_attempts_succeeded_user_req",
            "user_id",
            "requirement_uuid",
            postgresql_where=text("outcome = 'succeeded'"),
        ),
        Index(
            "ix_verification_attempts_user_req_created",
            "user_id",
            "requirement_uuid",
            text("created_at DESC"),
        ),
        Index("ix_verification_attempts_created_at", "created_at"),
        Index(
            "ix_verification_attempts_pending",
            "created_at",
            "id",
            postgresql_where=text("outcome IS NULL AND started_at IS NULL"),
        ),
        Index(
            "ix_verification_attempts_succeeded_completed_requirement_user",
            "completed_at",
            "requirement_uuid",
            "user_id",
            postgresql_where=text("outcome = 'succeeded'"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    requirement_uuid: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)

    artifact_schema_version: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )
    curriculum_version: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    content_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    requirement_snapshot: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    requirement_snapshot_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    snapshot_source: Mapped[str] = mapped_column(Text, nullable=False)
    payload_version: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    github_username_snapshot: Mapped[str | None] = mapped_column(Text, nullable=True)
    submission_value_kind: Mapped[str] = mapped_column(Text, nullable=False)
    submitted_value: Mapped[str] = mapped_column(Text, nullable=False)
    cloud_provider: Mapped[str | None] = mapped_column(Text, nullable=True)

    outcome: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    feedback_json: Mapped[list[dict] | None] = mapped_column(JSONB, nullable=True)
    validation_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    terminal_source: Mapped[str | None] = mapped_column(Text, nullable=True)


class PageViewDimension(StrEnum):
    """How a daily page-view count is broken down."""

    TOTAL = "total"
    PAGE = "page"
    COUNTRY = "country"
    REFERRER = "referrer"


class DailyPageViews(Base):
    """Browser page views for one UTC day, overall or for one dimension value."""

    __tablename__ = "daily_page_views"
    __table_args__ = (
        CheckConstraint(
            "dimension IN ('total', 'page', 'country', 'referrer')",
            name="ck_daily_page_views_dimension",
        ),
        CheckConstraint(
            "dimension <> 'total' OR value = ''",
            name="ck_daily_page_views_total_value",
        ),
        CheckConstraint("page_views >= 0", name="ck_daily_page_views_nonnegative"),
    )

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    dimension: Mapped[str] = mapped_column(Text, primary_key=True)
    # An empty value means unknown (country) or no referring site.
    value: Mapped[str] = mapped_column(Text, primary_key=True)
    page_views: Mapped[int] = mapped_column(BigInteger, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DailyPageReads(Base):
    """Active reading time for one UTC day, overall or for one page title."""

    __tablename__ = "daily_page_reads"
    __table_args__ = (
        CheckConstraint(
            "reads >= 0 AND finished_reads BETWEEN 0 AND reads "
            "AND active_seconds >= 0 AND median_active_seconds >= 0",
            name="ck_daily_page_reads_counts",
        ),
    )

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    # An empty page is the total for the day.
    page: Mapped[str] = mapped_column(Text, primary_key=True)
    reads: Mapped[int] = mapped_column(BigInteger, nullable=False)
    finished_reads: Mapped[int] = mapped_column(BigInteger, nullable=False)
    active_seconds: Mapped[int] = mapped_column(BigInteger, nullable=False)
    median_active_seconds: Mapped[int] = mapped_column(BigInteger, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
