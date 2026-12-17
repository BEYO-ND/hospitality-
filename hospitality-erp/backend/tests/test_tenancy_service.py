"""Tests for the platform-level tenancy service.

Needs the local PostgreSQL database with migration 0001.
"""
import asyncio
import uuid

import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.models.tenancy import Tenant
from app.services.tenancy import (
    DuplicateTenantCode,
    create_tenant,
    get_tenant,
    list_tenants,
    update_tenant,
)


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    code = f"svc-{uuid.uuid4().hex[:8]}"
    async with get_session_factory()() as session:
        tenant = await create_tenant(
            session,
            code=code,
            name="Service Tenant",
            region_code="eu-west",
            currency_code="EUR",
        )
        tenant_id = tenant.id
        await session.commit()

    try:
        async with get_session_factory()() as session:
            fetched = await get_tenant(session, tenant_id)
            assert fetched is not None and fetched.code == code
            tenants = await list_tenants(session)
            assert any(t.id == tenant_id for t in tenants)
            updated = await update_tenant(session, tenant_id, name="Renamed Tenant")
            assert updated.name == "Renamed Tenant"
            await session.commit()

        async with get_session_factory()() as session:
            with pytest.raises(DuplicateTenantCode):
                await create_tenant(
                    session,
                    code=code,
                    name="Duplicate",
                    region_code="eu-west",
                    currency_code="EUR",
                )
            await session.rollback()
    finally:
        async with get_session_factory()() as session:
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_tenant_service_crud() -> None:
    asyncio.run(_run())
