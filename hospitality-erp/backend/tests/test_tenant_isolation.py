"""Integration test: RLS isolates tenants through the verified context.

Requires the local PostgreSQL database with migration 0001 applied.
Skipped when the database is unreachable.
"""
import asyncio
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, ProgrammingError

from app.db import get_engine, get_session_factory
from app.tenant_context import tenant_session


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    t1 = uuid.uuid4()
    t2 = uuid.uuid4()
    suffix = uuid.uuid4().hex[:8]

    async with get_session_factory()() as session:
        for tenant_id, label in ((t1, "one"), (t2, "two")):
            await session.execute(
                text(
                    "INSERT INTO tenancy.tenant (id, code, name, region_code, currency_code) "
                    "VALUES (:id, :code, :name, 'test-region', 'EUR')"
                ),
                {"id": tenant_id, "code": f"rls-{label}-{suffix}", "name": f"RLS {label}"},
            )
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            await session.execute(
                text("INSERT INTO tenancy.tenant_setting (tenant_id, key, value) VALUES (:id, 'k', '\"v\"')"),
                {"id": t1},
            )
        async with tenant_session(t2) as session:
            await session.execute(
                text("INSERT INTO tenancy.tenant_setting (tenant_id, key, value) VALUES (:id, 'k', '\"v\"')"),
                {"id": t2},
            )

        async with tenant_session(t1) as session:
            visible = (await session.execute(text("SELECT tenant_id FROM tenancy.tenant_setting"))).scalars().all()
            assert visible == [t1]

        async with tenant_session(t2) as session:
            visible = (await session.execute(text("SELECT tenant_id FROM tenancy.tenant_setting"))).scalars().all()
            assert visible == [t2]

        with pytest.raises((DBAPIError, ProgrammingError)):
            async with tenant_session(t1) as session:
                await session.execute(
                    text("INSERT INTO tenancy.tenant_setting (tenant_id, key, value) VALUES (:id, 'cross', '1')"),
                    {"id": t2},
                )

        with pytest.raises((DBAPIError, ProgrammingError)):
            async with get_session_factory()() as session:
                await session.execute(text("SELECT count(*) FROM tenancy.tenant_setting"))
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                await session.execute(text("DELETE FROM tenancy.tenant_setting WHERE tenant_id = :id"), {"id": tenant_id})
        async with get_session_factory()() as session:
            await session.execute(text("DELETE FROM tenancy.tenant WHERE id IN (:a, :b)"), {"a": t1, "b": t2})
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_rls_isolation() -> None:
    asyncio.run(_run())
