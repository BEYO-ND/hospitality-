"""API tests for platform administration.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.audit import PlatformAuditLog
from app.models.identity import User
from app.models.platform import PlatformAdmin
from app.models.tenancy import Tenant
from app.services.tokens import create_access_token
from app.tenant_context import tenant_session


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    admin_user = uuid.uuid4()
    ordinary_user = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(User(id=admin_user, email=f"padmin-{suffix}@example.com", display_name="Platform Admin"))
        session.add(User(id=ordinary_user, email=f"puser-{suffix}@example.com", display_name="Ordinary User"))
        await session.flush()
        session.add(PlatformAdmin(user_id=admin_user, created_by=admin_user))
        await session.commit()

    admin_token, _ = create_access_token(
        user_id=admin_user, tenant_id=uuid.uuid4(), membership_id=uuid.uuid4(), session_id=uuid.uuid4()
    )
    user_token, _ = create_access_token(
        user_id=ordinary_user, tenant_id=uuid.uuid4(), membership_id=uuid.uuid4(), session_id=uuid.uuid4()
    )
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    user_headers = {"Authorization": f"Bearer {user_token}"}
    tenant_code = f"padmin-{suffix}"
    tenant_id = None

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            anonymous = await client.get("/api/v1/platform/tenants")
            assert anonymous.status_code == 401
            forbidden = await client.get("/api/v1/platform/tenants", headers=user_headers)
            assert forbidden.status_code == 403

            created = await client.post(
                "/api/v1/platform/tenants",
                json={"code": tenant_code, "name": "Platform Tenant", "region_code": "eu-west", "currency_code": "EUR"},
                headers=admin_headers,
            )
            assert created.status_code == 201
            tenant_id = created.json()["id"]
            duplicate = await client.post(
                "/api/v1/platform/tenants",
                json={"code": tenant_code, "name": "Duplicate", "region_code": "eu-west", "currency_code": "EUR"},
                headers=admin_headers,
            )
            assert duplicate.status_code == 409

            updated = await client.patch(
                f"/api/v1/platform/tenants/{tenant_id}",
                json={"name": "Renamed Tenant"},
                headers=admin_headers,
            )
            assert updated.status_code == 200
            assert updated.json()["name"] == "Renamed Tenant"

            granted = await client.post(
                "/api/v1/platform/admins", json={"user_id": str(ordinary_user)}, headers=admin_headers
            )
            assert granted.status_code == 201
            admins = await client.get("/api/v1/platform/admins", headers=admin_headers)
            admin_user_ids = {row["user_id"] for row in admins.json()}
            assert str(admin_user) in admin_user_ids
            assert str(ordinary_user) in admin_user_ids

            suspended = await client.patch(
                f"/api/v1/platform/admins/{ordinary_user}", json={"status": "suspended"}, headers=admin_headers
            )
            assert suspended.status_code == 200
            assert suspended.json()["status"] == "suspended"

        async with get_session_factory()() as session:
            # Platform-scope audit rows are outside the tenant policy; read as owner.
            await session.execute(text("ALTER TABLE audit.platform_audit_log NO FORCE ROW LEVEL SECURITY"))
            audit_rows = (
                await session.execute(text("SELECT action_code FROM audit.platform_audit_log ORDER BY performed_at"))
            ).scalars().all()
            await session.execute(text("ALTER TABLE audit.platform_audit_log FORCE ROW LEVEL SECURITY"))
            assert audit_rows == [
                "platform.tenant.created",
                "platform.tenant.updated",
                "platform.admin.granted",
                "platform.admin.suspended",
            ]
    finally:
        async with get_session_factory()() as session:
            # Platform-scope audit rows are outside the tenant policy; cleanup lifts the
            # guard and the force flag transactionally, then restores both.
            await session.execute(text("ALTER TABLE audit.platform_audit_log NO FORCE ROW LEVEL SECURITY"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(delete(PlatformAuditLog))
            await session.execute(text("ALTER TABLE audit.platform_audit_log ENABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log FORCE ROW LEVEL SECURITY"))
            await session.execute(delete(PlatformAdmin).where(PlatformAdmin.user_id.in_([admin_user, ordinary_user])))
            if tenant_id:
                await session.execute(delete(Tenant).where(Tenant.id == uuid.UUID(tenant_id)))
            await session.execute(delete(User).where(User.id.in_([admin_user, ordinary_user])))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_platform_admin_api() -> None:
    asyncio.run(_run())
