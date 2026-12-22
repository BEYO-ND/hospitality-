"""Platform admin creates a tenant administrator; tenant admin manages roles.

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
from app.models.identity import (
    Role,
    RolePermission,
    TenantMembership,
    TenantMembershipRole,
    User,
    UserCredential,
)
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
    platform_user = uuid.uuid4()
    tenant_id = uuid.uuid4()
    tenant_admin_user_id = None

    async with get_session_factory()() as session:
        session.add(User(id=platform_user, email=f"plat-{suffix}@example.com", display_name="Platform"))
        session.add(
            Tenant(id=tenant_id, code=f"tadmin-{suffix}", name="Tenant Admin", region_code="eu-west", currency_code="EUR")
        )
        await session.flush()
        session.add(PlatformAdmin(user_id=platform_user, created_by=platform_user))
        await session.commit()

    token, _ = create_access_token(
        user_id=platform_user, tenant_id=uuid.uuid4(), membership_id=uuid.uuid4(), session_id=uuid.uuid4()
    )
    headers = {"Authorization": f"Bearer {token}"}
    email = f"tenant-admin-{suffix}@example.com"

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            created = await client.post(
                f"/api/v1/platform/tenants/{tenant_id}/admins",
                json={"email": email, "password": "secret-password", "display_name": "Tenant Admin"},
                headers=headers,
            )
            assert created.status_code == 201, created.text
            body = created.json()
            tenant_admin_user_id = body["user_id"]
            assert body["created_user"] is True
            assert len(body["roles"]) == 1
            admin_role_id = body["roles"][0]

            again = await client.post(
                f"/api/v1/platform/tenants/{tenant_id}/admins",
                json={"email": email, "password": "another-password"},
                headers=headers,
            )
            assert again.status_code == 201, again.text
            assert again.json()["created_user"] is False
            assert again.json()["membership_id"] == body["membership_id"]

            tenant_headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": body["membership_id"]}
            memberships = await client.get("/api/v1/memberships", headers=tenant_headers)
            assert memberships.status_code == 200
            assert memberships.json()[0]["email"] == email

            renamed = await client.put(
                f"/api/v1/roles/{admin_role_id}",
                json={"name": "Super administrator"},
                headers=tenant_headers,
            )
            assert renamed.status_code == 200, renamed.text
            assert renamed.json()["name"] == "Super administrator"

            no_membership = await client.put(
                f"/api/v1/roles/{admin_role_id}",
                json={"name": "Nope"},
                headers={"X-Tenant-Id": str(tenant_id)},
            )
            assert no_membership.status_code == 401
    finally:
        async with get_session_factory()() as session:
            await session.execute(text("ALTER TABLE audit.platform_audit_log NO FORCE ROW LEVEL SECURITY"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(delete(PlatformAuditLog).where(PlatformAuditLog.tenant_id == tenant_id))
            await session.execute(text("ALTER TABLE audit.platform_audit_log ENABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log FORCE ROW LEVEL SECURITY"))
            await session.execute(delete(PlatformAdmin).where(PlatformAdmin.user_id == platform_user))
            await session.commit()
        async with tenant_session(tenant_id) as session:
            for model in (TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            user_ids = [platform_user]
            if tenant_admin_user_id:
                user_ids.append(uuid.UUID(tenant_admin_user_id))
            await session.execute(delete(UserCredential).where(UserCredential.user_id.in_(user_ids)))
            await session.execute(delete(User).where(User.id.in_(user_ids)))
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_platform_admin_creates_a_tenant_admin() -> None:
    asyncio.run(_run())
