"""Per-run PostgreSQL databases so concurrent pytest runs never share state."""

import hashlib
import os
import re
import socket
from uuid import uuid4

import asyncpg
from sqlalchemy.engine import URL, make_url

DEFAULT_DATABASE_URL = (
    "postgresql+asyncpg://postgres:postgres@127.0.0.1:55432/test_learn_to_cloud"
)
_PREFIX = "ltc_test_"
# Scopes stale cleanup to this machine because PIDs are only meaningful locally.
_HOST_TAG = hashlib.sha256(socket.gethostname().encode()).hexdigest()[:6]
_RUN_ID = f"{_HOST_TAG}_{os.getpid()}_{uuid4().hex[:6]}"
_NAME_PATTERN = re.compile(rf"^{_PREFIX}{_HOST_TAG}_(\d+)_[0-9a-f]{{6}}_\w+$")


def database_name(purpose: str) -> str:
    """Return this run's database name for ``purpose``."""
    return f"{_PREFIX}{_RUN_ID}_{purpose}"


def server_url() -> URL:
    """Return the configured PostgreSQL server URL."""
    return make_url(os.environ.get("DATABASE__URL", DEFAULT_DATABASE_URL))


def app_database_url() -> str:
    """Return the URL of this run's main test database."""
    url = server_url()
    return url.set(
        database=database_name("app"),
        host=url.host or "localhost",
        port=url.port or 5432,
    ).render_as_string(hide_password=False)


async def _admin_connection() -> asyncpg.Connection:
    url = server_url()
    return await asyncpg.connect(
        user=url.username,
        password=url.password,
        host=url.host or "localhost",
        port=url.port or 5432,
        database="postgres",
    )


async def create_database(name: str) -> None:
    """Create a fresh, empty database, replacing any leftover copy."""
    conn = await _admin_connection()
    try:
        await conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        await conn.execute(f'CREATE DATABASE "{name}"')
    finally:
        await conn.close()


async def drop_database(name: str) -> None:
    """Drop a database and terminate its remaining connections."""
    conn = await _admin_connection()
    try:
        await conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
    finally:
        await conn.close()


def _process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


async def drop_stale_databases() -> None:
    """Drop databases left behind by crashed runs on this machine."""
    conn = await _admin_connection()
    try:
        rows = await conn.fetch(
            "SELECT datname FROM pg_database WHERE datname LIKE $1",
            f"{_PREFIX}%",
        )
        for row in rows:
            match = _NAME_PATTERN.match(row["datname"])
            if match and not _process_alive(int(match.group(1))):
                await conn.execute(
                    f'DROP DATABASE IF EXISTS "{row["datname"]}" WITH (FORCE)'
                )
    finally:
        await conn.close()
