"""Optimistic locking: stale writers get a 409 instead of overwriting."""
import asyncio
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm.exc import StaleDataError

from app.concurrency import VersionConflict, ensure_version
from app.db import get_engine, get_session_factory
from app.main import create_app
from app.models.tenancy import Tenant


class _Row:
    version = 3


def test_ensure_version_accepts_matching_or_absent_version() -> None:
    ensure_version(_Row(), 3)
    ensure_version(_Row(), None)


def test_ensure_version_rejects_a_stale_copy() -> None:
    with pytest.raises(VersionConflict):
        ensure_version(_Row(), 2)


def test_version_conflict_is_a_409_envelope() -> None:
    test_app = create_app()

    @test_app.get("/conflict")
    async def conflict() -> None:
        raise VersionConflict()

    response = TestClient(test_app).get("/conflict")
    assert response.status_code == 409
    assert response.json()["code"] == "conflict"
    assert "reload and retry" in response.json()["message"]


def test_stale_data_error_is_a_409_envelope() -> None:
    test_app = create_app()

    @test_app.get("/stale")
    async def stale() -> None:
        raise StaleDataError("UPDATE matched no rows")

    response = TestClient(test_app).get("/stale")
    assert response.status_code == 409
    assert response.json()["code"] == "conflict"


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _concurrent_updates() -> None:
    tenant_id = uuid.uuid4()
    suffix = uuid.uuid4().hex[:8]
    async with get_session_factory()() as session:
        session.add(
            Tenant(
                id=tenant_id,
                code=f"ver-{suffix}",
                name="Original",
                region_code="test-region",
                currency_code="EUR",
            )
        )
        await session.commit()
    try:
        async with get_session_factory()() as first, get_session_factory()() as second:
            first_copy = await first.get(Tenant, tenant_id)
            second_copy = await second.get(Tenant, tenant_id)
            assert first_copy.version == second_copy.version == 1

            first_copy.name = "First writer"
            await first.commit()

            second_copy.name = "Second writer"
            with pytest.raises(StaleDataError):
                await second.commit()
    finally:
        async with get_session_factory()() as session:
            await session.execute(text("DELETE FROM tenancy.tenant WHERE id = :id"), {"id": tenant_id})
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _concurrent_updates()
    finally:
        await get_engine().dispose()


def test_concurrent_sessions_cannot_lose_an_update() -> None:
    asyncio.run(_run())
