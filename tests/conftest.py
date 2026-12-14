"""Pytest configuration and shared fixtures.

This module provides:
- Test database setup with real PostgreSQL (via Docker)
- Async session fixtures for repository/service tests

Architecture follows best practices from:
- https://pythonspeed.com/articles/faster-db-tests/
- https://pythonspeed.com/articles/verified-fakes/
"""

# Set environment variables BEFORE any imports that trigger Settings validation
import os
import socket

from tests.support.databases import app_database_url

# Point all in-process and subprocess consumers at this run's database.
os.environ["DATABASE__URL"] = app_database_url()
os.environ.setdefault("GITHUB__TOKEN", "test_github_token")
os.environ.setdefault("LABS__VERIFICATION_SECRET", "test_ctf_secret_must_be_32_chars!")
os.environ.setdefault("ENVIRONMENT", "development")
# Env vars beat a developer's local .env in pydantic-settings' source
# priority (init kwargs > env vars > dotenv > secrets file), so pinning
# these here keeps tests isolated from real OAuth/session values that may
# be set in a local .env for running the app.
os.environ.setdefault("OAUTH__CLIENT_ID", "")
os.environ.setdefault("OAUTH__CLIENT_SECRET", "")
os.environ.setdefault("SESSION__SECRET_KEY", "")

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from learn_to_cloud.core.config import (
    CorsConfig,
    DatabaseConfig,
    Environment,
    OAuthConfig,
    SessionConfig,
    WebSecurityConfig,
    WebSettings,
)
from learn_to_cloud.core.database import Base
from tests.support.databases import (
    create_database,
    database_name,
    drop_database,
    drop_stale_databases,
)

TEST_DATABASE_URL = os.environ["DATABASE__URL"]
_TEST_DB_NAME = database_name("app")
_DB_HOST = make_url(TEST_DATABASE_URL).host
_DB_PORT = make_url(TEST_DATABASE_URL).port

# =============================================================================
# Test Settings
# =============================================================================


@pytest.fixture(scope="session")
def test_settings() -> WebSettings:
    """Create test settings pointing to test database.

    Uses the same PostgreSQL instance from docker-compose but a separate database.
    """
    return WebSettings(
        database=DatabaseConfig(url=TEST_DATABASE_URL),
        environment=Environment.DEVELOPMENT,
        web_security=WebSecurityConfig(require_https=False),
        oauth=OAuthConfig(
            client_id="test_github_client_id",
            client_secret="test_github_client_secret",
        ),
        session=SessionConfig(secret_key="test_session_secret_key_for_testing"),
        cors=CorsConfig(allowed_origins=""),
    )


# =============================================================================
# Database Fixtures
# =============================================================================

_DB_AVAILABLE = None


def _check_db_available() -> bool:
    """Check if PostgreSQL is available. Cached after first check."""
    global _DB_AVAILABLE
    if _DB_AVAILABLE is not None:
        return _DB_AVAILABLE

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((_DB_HOST, _DB_PORT))
        sock.close()
        _DB_AVAILABLE = result == 0
    except Exception:
        _DB_AVAILABLE = False

    return _DB_AVAILABLE


@pytest_asyncio.fixture(scope="session")
async def test_engine() -> AsyncGenerator[AsyncEngine]:
    """Create this run's test database and its tables once per session."""
    if not _check_db_available():
        pytest.fail("PostgreSQL not available - is the database running?")

    await drop_stale_databases()
    await create_database(_TEST_DB_NAME)

    engine = create_async_engine(
        TEST_DATABASE_URL,
        poolclass=NullPool,
        echo=False,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()
    await drop_database(_TEST_DB_NAME)


@pytest_asyncio.fixture(scope="function")
async def db_session(
    test_engine: AsyncEngine,
) -> AsyncGenerator[AsyncSession]:
    """Create a test database session with transaction rollback.

    Each test runs in a transaction that's rolled back at the end,
    ensuring test isolation without the overhead of recreating tables.
    """
    connection = await test_engine.connect()

    transaction = await connection.begin()

    async_session_factory = async_sessionmaker(
        bind=connection,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    session = async_session_factory()

    try:
        yield session
    finally:
        await session.close()
        await transaction.rollback()
        await connection.close()


def _quote_table_name(name: str) -> str:
    return ".".join(f'"{part}"' for part in name.split("."))


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Mark tests that use the shared database integration and the rest unit."""
    misplaced = []
    for item in items:
        markers = {m.name for m in item.iter_markers()} & {"unit", "integration"}
        uses_db = "test_engine" in getattr(item, "fixturenames", ())
        if not markers:
            item.add_marker(pytest.mark.integration if uses_db else pytest.mark.unit)
        elif markers == {"unit"} and uses_db:
            misplaced.append(item.nodeid)
    if misplaced:
        raise pytest.UsageError(
            "Tests marked unit use the database; mark them integration so "
            "cleanup runs:\n" + "\n".join(misplaced)
        )


@pytest_asyncio.fixture(autouse=True)
async def cleanup_database(
    request: pytest.FixtureRequest,
):
    """Truncate tables after integration tests to keep data isolated.

    Only requests `test_engine` when an integration marker is present,
    so pure unit tests never trigger the database session fixture.
    """
    yield

    if request.node.get_closest_marker("integration") is None:
        return

    if not _check_db_available():
        pytest.fail("PostgreSQL not available - is the database running?")

    engine: AsyncEngine = request.getfixturevalue("test_engine")

    table_names = [table.fullname for table in Base.metadata.sorted_tables]
    if not table_names:
        return

    quoted_tables = ", ".join(_quote_table_name(name) for name in table_names)
    async with engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {quoted_tables} RESTART IDENTITY CASCADE"))
