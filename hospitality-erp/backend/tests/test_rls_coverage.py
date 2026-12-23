"""CI guard: every tenant-owned table enforces FORCE RLS and tenant_isolation.

Requires the local PostgreSQL database with migrations applied; skipped if the
database is unreachable.
"""
import asyncio
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.db import dispose_engine, get_engine, get_session_factory

TENANT_TABLES_SQL = text(
    """
    SELECT n.nspname AS schema, c.relname AS table_name,
           c.relforcerowsecurity AS force_rls,
           (SELECT count(*) FROM pg_policy p
             WHERE p.polrelid = c.oid AND p.polname = 'tenant_isolation'
               AND p.polcmd = '*' AND p.polqual IS NOT NULL AND p.polwithcheck IS NOT NULL) AS valid_policies
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname NOT IN ('pg_catalog', 'information_schema', 'auth', 'realtime', 'storage', 'vault')
      AND c.relkind IN ('r', 'p')
      AND c.relname NOT LIKE 'alembic%'
      AND EXISTS (
          SELECT 1 FROM pg_attribute a
           WHERE a.attrelid = c.oid AND a.attname = 'tenant_id' AND NOT a.attisdropped
      )
    ORDER BY n.nspname, c.relname
    """
)


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
    finally:
        await dispose_engine()


DB_AVAILABLE = asyncio.run(_db_available())


@pytest.mark.skipif(not DB_AVAILABLE, reason="local PostgreSQL is unavailable")
def test_every_tenant_table_has_force_rls_and_isolation_policy() -> None:
    async def scenario() -> None:
        engine = get_engine()
        try:
            async with engine.connect() as conn:
                rows = (await conn.execute(TENANT_TABLES_SQL)).all()
                assert len(rows) > 100, "tenant table discovery failed"
                missing = [
                    f"{r.schema}.{r.table_name}"
                    for r in rows
                    if not r.force_rls or r.valid_policies != 1
                ]
                assert missing == [], f"Tables missing FORCE RLS or tenant_isolation policy: {missing}"

                role = (
                    await conn.execute(
                        text("SELECT current_user, rolbypassrls FROM pg_roles WHERE rolname = current_user")
                    )
                ).one()
                assert role[1] is False, f"PostgreSQL role {role[0]} bypasses RLS"
        finally:
            await dispose_engine()

    asyncio.run(scenario())


@pytest.mark.skipif(not DB_AVAILABLE, reason="local PostgreSQL is unavailable")
def test_unrelated_tenant_sees_no_rows_in_any_tenant_table() -> None:
    """Set a non-existent tenant context and assert every tenant table filters to zero rows."""

    async def scenario() -> None:
        engine = get_engine()
        try:
            async with engine.connect() as conn:
                tables = (await conn.execute(TENANT_TABLES_SQL)).all()
            foreign = uuid.uuid4()
            async with engine.connect() as conn:
                await conn.execute(text("SELECT set_config('app.tenant_id', :tid, true)"), {"tid": str(foreign)})
                leaks = []
                for row in tables:
                    count = (
                        await conn.execute(text(f'SELECT count(*) FROM "{row.schema}"."{row.table_name}"'))
                    ).scalar_one()
                    if count:
                        leaks.append(f"{row.schema}.{row.table_name} ({count} rows)")
                assert leaks == [], f"RLS leak with foreign tenant context: {leaks}"
        finally:
            await dispose_engine()

    asyncio.run(scenario())


@pytest.mark.skipif(not DB_AVAILABLE, reason="local PostgreSQL is unavailable")
def test_missing_tenant_context_fails_closed_on_tenant_table() -> None:
    async def scenario() -> None:
        try:
            async with get_session_factory()() as session:
                # current_setting('app.tenant_id') without a default errors when unset,
                # so reads and writes both fail closed.
                with pytest.raises(DBAPIError):
                    await session.execute(text("SELECT count(*) FROM tenancy.tenant_setting"))
            async with get_session_factory()() as session:
                with pytest.raises(DBAPIError):
                    await session.execute(
                        text("INSERT INTO tenancy.tenant_setting (tenant_id, key, value) VALUES (:tid, 'k', '1')"),
                        {"tid": uuid.uuid4()},
                    )
        finally:
            await dispose_engine()

    asyncio.run(scenario())
