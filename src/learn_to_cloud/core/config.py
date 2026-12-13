"""Application configuration split by runtime profile."""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
from typing import Any, Self

from pydantic import BaseModel, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    """Runtime environment for the webapp."""

    DEVELOPMENT = "development"
    PRODUCTION = "production"


_DEV_SESSION_SECRET = "dev-secret-key-change-in-production"

_SETTINGS_CONFIG = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8",
    env_nested_delimiter="__",
    nested_model_default_partial_update=True,
    extra="ignore",
    frozen=True,
)


def _load_from_environment[SettingsT: BaseSettings](
    settings_type: type[SettingsT],
) -> SettingsT:
    values: dict[str, Any] = {}
    return settings_type(**values)


class FrozenConfig(BaseModel):
    """Immutable nested config base."""

    model_config = {"frozen": True}


class DatabaseConfig(FrozenConfig):
    """Database connection, pool, and timeout config."""

    url: str = ""

    # Azure PostgreSQL with Managed Identity takes precedence over url.
    host: str = ""
    port: int = 5432
    name: str = "learntocloud"
    user: str = ""

    timeout: int = 30
    pool_size: int = 5
    pool_max_overflow: int = 5
    pool_timeout: int = 30
    pool_recycle: int = 1800
    statement_timeout_ms: int = 10000
    echo: bool = False

    @model_validator(mode="after")
    def _validate_database(self) -> Self:
        if not self.url and not self.use_azure_postgres:
            raise ValueError(
                "Database configuration required. "
                "Set DATABASE__URL for direct connection, "
                "or DATABASE__HOST + DATABASE__USER for Azure Managed Identity."
            )
        return self

    @property
    def use_azure_postgres(self) -> bool:
        """When True, connection is built from Azure PostgreSQL fields."""
        return bool(self.host and self.user)


class GitHubConfig(FrozenConfig):
    """Server-to-server GitHub API access."""

    token: str = ""


class LabsConfig(FrozenConfig):
    """Lab verification config."""

    verification_secret: str = ""


class HttpConfig(FrozenConfig):
    """Shared outbound HTTP config."""

    external_api_timeout: float = 15.0


class VerificationWorkerConfig(FrozenConfig):
    """Limits for the API's sequential verification worker."""

    poll_interval_seconds: float = Field(default=5, gt=0)
    execution_timeout_seconds: int = Field(default=180, ge=1)
    queue_timeout_seconds: int = Field(default=600, ge=1)
    shutdown_timeout_seconds: int = Field(default=10, ge=1, le=20)


class ContentConfig(FrozenConfig):
    """Authored curriculum content config."""

    dir: str = ""

    @property
    def dir_path(self) -> Path:
        """Resolve authored curriculum YAML for sync and validation jobs."""
        if self.dir:
            return Path(self.dir)

        source_content = Path(
            str(files("learn_to_cloud").joinpath("content", "phases"))
        )
        if source_content.exists():
            return source_content

        raise RuntimeError(
            "CONTENT__DIR is required when authored curriculum YAML is not "
            "available from the source tree."
        )


class OAuthConfig(FrozenConfig):
    """User-facing GitHub OAuth config."""

    client_id: str = ""
    client_secret: str = ""


class SessionConfig(FrozenConfig):
    """OAuth cookie signing and server-enforced authentication lifetimes."""

    secret_key: str = _DEV_SESSION_SECRET
    oauth_state_max_age_seconds: int = Field(default=600, gt=0, le=600)
    idle_timeout_seconds: int = Field(default=604800, gt=0, le=604800)
    absolute_timeout_seconds: int = Field(default=2592000, gt=0, le=2592000)

    @model_validator(mode="after")
    def _validate_lifetimes(self) -> Self:
        if self.idle_timeout_seconds > self.absolute_timeout_seconds:
            raise ValueError("Session idle timeout must not exceed absolute timeout.")
        return self


class CorsConfig(FrozenConfig):
    """Frontend URL and CORS config."""

    allowed_origins: str = ""
    frontend_url: str = "http://localhost:4280"

    def origin_list(self, *, is_development: bool) -> list[str]:
        """Combine localhost, frontend_url, and CSV configured origins."""
        origins: list[str] = []

        if is_development:
            origins.extend(
                [
                    "http://localhost:3000",
                    "http://localhost:4280",
                ]
            )

        if self.frontend_url and self.frontend_url not in origins:
            origins.append(self.frontend_url)

        if self.allowed_origins:
            for origin in self.allowed_origins.split(","):
                origin = origin.strip()
                if origin and origin not in origins:
                    origins.append(origin)

        return origins


class FrontendTelemetryConfig(FrozenConfig):
    """Frontend telemetry config exposed to templates."""

    applicationinsights_connection_string: str = ""
    sampling_percentage: float = Field(default=100.0, ge=0.0, le=100.0)


class SiteTrafficConfig(FrozenConfig):
    """Daily page-view history copied from frontend Application Insights."""

    application_insights_resource_id: str = ""
    refresh_interval_seconds: float = Field(default=3600, gt=0)
    # Late telemetry can still arrive for recent days, so they are re-read.
    refresh_days: int = Field(default=3, ge=1)
    # Application Insights tables keep at least 90 days; skip the oldest day,
    # which may be partially purged.
    backfill_days: int = Field(default=89, ge=1, le=89)
    query_timeout_seconds: float = Field(default=60, gt=0)

    @model_validator(mode="after")
    def _validate_window(self) -> Self:
        if self.refresh_days > self.backfill_days:
            raise ValueError("Site traffic refresh_days must not exceed backfill_days.")
        resource_id = self.application_insights_resource_id
        if resource_id and not resource_id.lower().startswith("/subscriptions/"):
            raise ValueError("Site traffic resource ID must be an Azure resource ID.")
        return self

    @property
    def enabled(self) -> bool:
        return bool(self.application_insights_resource_id)


class WebSecurityConfig(FrozenConfig):
    """Web security and documentation toggles."""

    require_https: bool = True
    enable_docs: bool = False


class MigrationSettings(BaseSettings):
    """Settings loaded by Alembic and migration jobs."""

    model_config = _SETTINGS_CONFIG

    database: DatabaseConfig


class WorkerSettings(BaseSettings):
    """Settings for background workers and shared verification code."""

    model_config = _SETTINGS_CONFIG

    github: GitHubConfig = GitHubConfig()
    labs: LabsConfig = LabsConfig()
    http: HttpConfig = HttpConfig()
    content: ContentConfig = ContentConfig()


class WebSettings(BaseSettings):
    """Settings for the FastAPI webapp."""

    model_config = _SETTINGS_CONFIG

    environment: Environment = Environment.PRODUCTION
    database: DatabaseConfig
    oauth: OAuthConfig = OAuthConfig()
    session: SessionConfig = SessionConfig()
    cors: CorsConfig = CorsConfig()
    frontend_telemetry: FrontendTelemetryConfig = FrontendTelemetryConfig()
    site_traffic: SiteTrafficConfig = SiteTrafficConfig()
    verification_worker: VerificationWorkerConfig = VerificationWorkerConfig()
    web_security: WebSecurityConfig = WebSecurityConfig()
    startup_timeout: int = 60

    @model_validator(mode="after")
    def _validate_web(self) -> Self:
        if self.environment is Environment.PRODUCTION:
            if not self.oauth.client_id or not self.oauth.client_secret:
                raise ValueError(
                    "OAUTH__CLIENT_ID and OAUTH__CLIENT_SECRET must be set "
                    "when ENVIRONMENT=production."
                )
            if (
                not self.session.secret_key
                or self.session.secret_key == _DEV_SESSION_SECRET
            ):
                raise ValueError(
                    "SESSION__SECRET_KEY must be set to a secure random value "
                    "when ENVIRONMENT=production."
                )
        return self

    @property
    def is_development(self) -> bool:
        return self.environment is Environment.DEVELOPMENT

    @property
    def allowed_origins(self) -> list[str]:
        return self.cors.origin_list(is_development=self.is_development)


@lru_cache
def get_migration_settings() -> MigrationSettings:
    """Return cached migration settings."""
    return _load_from_environment(MigrationSettings)


@lru_cache
def get_worker_settings() -> WorkerSettings:
    """Return cached worker settings."""
    return _load_from_environment(WorkerSettings)


@lru_cache
def get_web_settings() -> WebSettings:
    """Return cached web settings for FastAPI dependency injection."""
    return _load_from_environment(WebSettings)
