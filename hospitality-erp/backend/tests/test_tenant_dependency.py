"""API tests for the tenant dependency.

The isolation test needs the local PostgreSQL database with migration 0001.
It is skipped when the database is unreachable.
"""
import asyncio
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import get_engine, get_session_factory
from app.main import app
from app.tenant_context import tenant_session


def test_missing_tenant_context_is_rejected() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/tenant-settings")
    assert response.status_code == 401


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
                {"id": tenant_id, "code": f"api-{label}-{suffix}", "name": f"API {label}"},
            )
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            await session.execute(
                text("INSERT INTO tenancy.tenant_setting (tenant_id, key, value) VALUES (:id, 't1-key', '\"one\"')"),
                {"id": t1},
            )
        async with tenant_session(t2) as session:
            await session.execute(
                text("INSERT INTO tenancy.tenant_setting (tenant_id, key, value) VALUES (:id, 't2-key', '\"two\"')"),
                {"id": t2},
            )

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            r1 = await client.get("/api/v1/tenant-settings", headers={"X-Tenant-Id": str(t1)})
            assert r1.status_code == 200
            assert [row["key"] for row in r1.json()] == ["t1-key"]

            r2 = await client.get("/api/v1/tenant-settings", headers={"X-Tenant-Id": str(t2)})
            assert r2.status_code == 200
            assert [row["key"] for row in r2.json()] == ["t2-key"]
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


def test_tenant_settings_are_isolated_per_request() -> None:
    asyncio.run(_run())
