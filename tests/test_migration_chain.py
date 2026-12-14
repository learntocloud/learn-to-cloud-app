"""Standard migration tests powered by pytest-alembic.

Provides the standard suite of migration safety checks:
- upgrade: full chain from base to head succeeds
- model_definitions_match_ddl: models and migrations are in sync
- up_down_consistency: every downgrade succeeds
- single_head_revision: no branching history

See: https://github.com/learntocloud/learn-to-cloud-app/issues/439
"""

from __future__ import annotations

import asyncio

import pytest
from pytest_alembic.config import Config as PytestAlembicConfig
from pytest_alembic.tests import (
    test_model_definitions_match_ddl,
    test_single_head_revision,
    test_up_down_consistency,
    test_upgrade,
)
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from learn_to_cloud import migrations
from tests.support.databases import (
    create_database,
    database_name,
    drop_database,
    server_url,
)

MIGRATION_DB = database_name("migrations")

pytestmark = pytest.mark.integration

# Re-export built-in tests so pytest discovers them.
__all__ = [
    "test_upgrade",
    "test_single_head_revision",
    "test_model_definitions_match_ddl",
    "test_up_down_consistency",
]


# ------------------------------------------------------------------ #
# pytest-alembic fixtures
# ------------------------------------------------------------------ #


@pytest.fixture()
def alembic_config():
    """Point pytest-alembic at the packaged migration scripts."""

    return PytestAlembicConfig(
        config_options={"script_location": migrations.SCRIPT_LOCATION},
    )


@pytest.fixture()
def alembic_engine():
    """Provide a clean, dedicated database for migration tests.

    NullPool keeps connections from leaking across the event loops that
    pytest-alembic and env.py each create with ``asyncio.run``.
    """
    asyncio.run(create_database(MIGRATION_DB))
    engine = create_async_engine(
        server_url().set(database=MIGRATION_DB), poolclass=NullPool
    )
    yield engine
    asyncio.run(engine.dispose())
    asyncio.run(drop_database(MIGRATION_DB))
