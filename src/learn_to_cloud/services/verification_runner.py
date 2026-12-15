"""Execute an already-claimed verification attempt in the API worker."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from learn_to_cloud.services.verification_attempt_executor import (
    finalize_verification_attempt,
    prepare_verification_attempt,
)
from learn_to_cloud.verification.engine import run_verification


async def execute_verification_attempt(
    attempt_id: UUID,
    *,
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    """Prepare, verify, and finalize once; unexpected errors reach the worker."""
    attempt = await prepare_verification_attempt(
        attempt_id, session_maker=session_maker
    )
    run_result = await run_verification(attempt)
    await finalize_verification_attempt(run_result, session_maker=session_maker)
