"""Check the local dog-food environment and ensure its single local user exists.

Run from the repository root before a dog-food session:

    uv run poe dogfood-preflight

The dog-food identity comes from ``dogfood_identity`` in ``dogfood_session.py``
(``DOGFOOD_GITHUB_USERNAME`` and ``DOGFOOD_GITHUB_ID``). The defaults are a real
public GitHub account, because
auto-derived verifications query GitHub for that username. Only the public ID and
username are stored; no GitHub token is created.

The last stdout line is JSON with ``ok``, ``github_username``, and ``user_id``.
Exit status is 1 when a required check fails.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any, NamedTuple

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from learn_to_cloud.core.config import (
    WebSettings,
    WorkerSettings,
    get_web_settings,
    get_worker_settings,
)
from learn_to_cloud.models import User

REPO_ROOT = Path(__file__).resolve().parents[1]
CHROMIUM_CHECK = (
    "import os\n"
    "from playwright.sync_api import sync_playwright\n"
    "with sync_playwright() as p:\n"
    "    raise SystemExit(0 if os.path.exists(p.chromium.executable_path) else 1)\n"
)


class Check(NamedTuple):
    name: str
    ok: bool
    detail: str
    required: bool = True


def _load_script(name: str) -> ModuleType:
    path = Path(__file__).with_name(f"{name}.py")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def migration_heads() -> set[str]:
    config = Config(toml_file=str(REPO_ROOT / "pyproject.toml"))
    return set(ScriptDirectory.from_config(config).get_heads())


async def check_migrations(engine: AsyncEngine, heads: set[str]) -> Check:
    async with engine.connect() as conn:
        exists = await conn.scalar(text("SELECT to_regclass('public.alembic_version')"))
        current = (
            set(
                (
                    await conn.scalars(text("SELECT version_num FROM alembic_version"))
                ).all()
            )
            if exists
            else set()
        )
    if current == heads:
        return Check("migrations", True, "database is at head")
    return Check(
        "migrations",
        False,
        f"database is at {sorted(current) or 'no revision'}, head is {sorted(heads)}; "
        "run: uv run alembic upgrade head",
    )


async def ensure_user(engine: AsyncEngine, identity: Any) -> Check:
    """Create the dog-food user when missing; never change another account."""
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as db, db.begin():
        by_name = await db.scalar(
            select(User).where(User.github_username == identity.github_username)
        )
        if by_name is not None:
            if by_name.id != identity.user_id:
                return Check(
                    "user",
                    False,
                    f"{identity.github_username} exists with a different user ID; "
                    "set DOGFOOD_GITHUB_ID to match it",
                )
            return Check("user", True, f"{identity.github_username} exists")
        by_id = await db.get(User, identity.user_id)
        if by_id is not None:
            return Check(
                "user",
                False,
                "the dog-food user ID belongs to a different username; "
                "set DOGFOOD_GITHUB_USERNAME to match it",
            )
        db.add(User(id=identity.user_id, github_username=identity.github_username))
    return Check("user", True, f"created {identity.github_username}")


async def check_database(settings: WebSettings, identity: Any) -> list[Check]:
    try:
        _load_script("dogfood_session").validate_local_target(settings)
    except ValueError as exc:
        return [Check("database", False, str(exc))]
    engine = create_async_engine(settings.database.url, hide_parameters=True)
    try:
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        except (OSError, ConnectionError) as exc:
            return [
                Check(
                    "database",
                    False,
                    f"cannot connect ({type(exc).__name__}); "
                    "run: bash scripts/setup.sh",
                )
            ]
        checks = [Check("database", True, "reachable")]
        migrations = await check_migrations(engine, migration_heads())
        checks.append(migrations)
        if migrations.ok:
            checks.append(await ensure_user(engine, identity))
        return checks
    finally:
        await engine.dispose()


def check_lab_secret(settings: WorkerSettings) -> Check:
    local_secret = _load_script("mint_lab_token").LOCAL_DEV_SECRET
    if settings.labs.verification_secret == local_secret:
        return Check("lab secret", True, "local value configured")
    return Check(
        "lab secret",
        False,
        f"set LABS__VERIFICATION_SECRET={local_secret} in .env, "
        "or run: bash scripts/setup.sh",
    )


def _succeeds(command: list[str], *, stdin: str | None = None) -> bool:
    try:
        result = subprocess.run(
            command,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
            cwd=REPO_ROOT,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def check_chromium(run: Callable[..., bool] = _succeeds) -> Check:
    if run(["uv", "run", "--with", "playwright", "python", "-"], stdin=CHROMIUM_CHECK):
        return Check("chromium", True, "Playwright Chromium installed")
    return Check(
        "chromium",
        False,
        "run: uv run --with playwright playwright install chromium",
    )


def check_azure(run: Callable[..., bool] = _succeeds) -> Check:
    signed_in = shutil.which("az") is not None and run(
        ["az", "account", "show", "--output", "none"]
    )
    return Check(
        "azure",
        signed_in,
        "signed in"
        if signed_in
        else "needed only for Phase 6-7 LLM grading; run: az login",
        required=False,
    )


def check_github_token(settings: WorkerSettings) -> Check:
    configured = bool(settings.github.token)
    return Check(
        "github token",
        configured,
        "configured"
        if configured
        else "optional; unauthenticated GitHub API allows 60 requests an hour",
        required=False,
    )


def run_checks(web: WebSettings, worker: WorkerSettings, identity: Any) -> list[Check]:
    if not web.is_development:
        return [Check("environment", False, "set ENVIRONMENT=development in .env")]
    return [
        *asyncio.run(check_database(web, identity)),
        check_lab_secret(worker),
        check_chromium(),
        check_azure(),
        check_github_token(worker),
    ]


def main() -> None:
    identity = _load_script("dogfood_session").dogfood_identity()
    checks = run_checks(get_web_settings(), get_worker_settings(), identity)
    for check in checks:
        status = "ok" if check.ok else ("MISSING" if check.required else "warn")
        print(f"{status:>7}  {check.name}: {check.detail}")
    ok = all(check.ok for check in checks if check.required)
    print(
        json.dumps(
            {
                "ok": ok,
                "github_username": identity.github_username,
                "user_id": identity.user_id,
            }
        )
    )
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
