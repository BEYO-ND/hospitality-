"""Verified tenant context for database sessions.

The tenant id passed here must come from a verified source (membership, event
envelope), never from request input. The context is transaction-local.
"""
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session_factory


@asynccontextmanager
async def tenant_session(tenant_id: uuid.UUID) -> AsyncIterator[AsyncSession]:
    """Open a session whose RLS context is the given verified tenant id.

    The setting is applied with `set_config(..., is_local => true)`, so it ends
    with the transaction. The context manager commits on success and rolls back
    on error; callers must not commit mid-block or the context is lost.
    """
    # Fail closed on anything that is not a verified tenant UUID: there is no
    # default tenant to fall back to.
    if not isinstance(tenant_id, uuid.UUID):
        raise ValueError("tenant context requires a verified tenant UUID")
    async with get_session_factory()() as session:
        await session.execute(
            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
            {"tenant_id": str(tenant_id)},
        )
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
