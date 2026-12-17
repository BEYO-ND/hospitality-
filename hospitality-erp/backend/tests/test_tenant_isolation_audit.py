"""Security invariant: every tenant-owned table has forced RLS and a policy.

This audits the live database catalog instead of trusting migration review.
Needs the local PostgreSQL database with migrations applied.
"""
import asyncio

import pytest
from sqlalchemy import text

from app.db import get_engine, get_session_factory

TENANT_TABLES = """
SELECT n.nspname AS schema_name,
       c.relname AS table_name,
       c.relrowsecurity,
       c.relforcerowsecurity,
       (SELECT count(*) FROM pg_policy p WHERE p.polrelid = c.oid) AS policy_count
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE c.relkind = 'r'
  AND n.nspname NOT IN ('pg_catalog', 'information_schema')
  AND EXISTS (
      SELECT 1 FROM information_schema.columns col
      WHERE col.table_schema = n.nspname AND col.table_name = c.relname AND col.column_name = 'tenant_id'
  )
ORDER BY n.nspname, c.relname
"""


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    async with get_session_factory()() as session:
        rows = (await session.execute(text(TENANT_TABLES))).all()

    assert len(rows) >= 100, "expected the full tenant-owned table set"
    problems = [
        f"{row.schema_name}.{row.table_name}: rls={row.relrowsecurity} force={row.relforcerowsecurity} policies={row.policy_count}"
        for row in rows
        if not (row.relrowsecurity and row.relforcerowsecurity) or row.policy_count == 0
    ]
    assert problems == [], "\n".join(problems)
    print(f"tenant-owned tables audited: {len(rows)} (all with forced RLS and policies)")


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_every_tenant_table_is_rls_protected() -> None:
    asyncio.run(_run())
