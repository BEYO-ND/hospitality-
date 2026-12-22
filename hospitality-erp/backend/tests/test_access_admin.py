"""API tests for tenant settings and access administration endpoints.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.identity import (
    Permission,
    Role,
    RolePermission,
    TenantInvitation,
    TenantMembership,
    TenantMembershipRole,
    User,
    UserSession,
)
from app.models.tenancy import Tenant, TenantSetting
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "identity.role.read",
    "tenancy.setting.update",
    "identity.role.create",
    "identity.permission.read",
    "identity.membership.read",
    "identity.membership_role.assign",
    "identity.membership.invite",
]


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    tenant_id = uuid.uuid4()
    user_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"admin-{suffix}", name="Admin Tenant", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"admin-{suffix}@example.com", display_name="Admin User"))
        permission_ids = []
        for code in PERMISSION_CODES:
            existing = (await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code=code.split(".")[0])
                session.add(row)
                await session.flush()
                existing = row.id
            permission_ids.append(existing)
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            admin_role = Role(tenant_id=tenant_id, code="admin", name="Administrator", created_by=user_id)
            membership = TenantMembership(tenant_id=tenant_id, user_id=user_id, status="active", created_by=user_id)
            session.add_all([admin_role, membership])
            await session.flush()
            for permission_id in permission_ids:
                session.add(RolePermission(tenant_id=tenant_id, role_id=admin_role.id, permission_id=permission_id, created_by=user_id))
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=membership.id,
                    role_id=admin_role.id,
                    assigned_by=user_id,
                    assigned_at=datetime.now(timezone.utc),
                )
            )
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            put = await client.put("/api/v1/tenant-settings/theme", json={"value": {"mode": "dark"}}, headers=headers)
            assert put.status_code == 200
            settings = await client.get("/api/v1/tenant-settings", headers=headers)
            assert settings.status_code == 200
            assert any(row["key"] == "theme" and row["value"] == {"mode": "dark"} for row in settings.json())

            created = await client.post("/api/v1/roles", json={"code": "auditor", "name": "Auditor"}, headers=headers)
            assert created.status_code == 201
            duplicate = await client.post("/api/v1/roles", json={"code": "auditor", "name": "Auditor"}, headers=headers)
            assert duplicate.status_code == 409
            roles = await client.get("/api/v1/roles", headers=headers)
            assert {row["code"] for row in roles.json()} == {"admin", "auditor"}

            paged = await client.get("/api/v1/roles?limit=1&offset=1", headers=headers)
            assert paged.status_code == 200
            assert [row["code"] for row in paged.json()] == ["auditor"]
            invalid_page = await client.get("/api/v1/roles?limit=0", headers=headers)
            assert invalid_page.status_code == 422

            permissions = await client.get("/api/v1/permissions", headers=headers)
            assert permissions.status_code == 200
            assert set(PERMISSION_CODES).issubset({row["code"] for row in permissions.json()})

            memberships = await client.get("/api/v1/memberships", headers=headers)
            assert memberships.status_code == 200
            assert [row["id"] for row in memberships.json()] == [str(membership_id)]

            auditor_id = created.json()["id"]
            invited = await client.post(
                "/api/v1/memberships/invitations",
                json={"email": f"invited-{suffix}@example.com"},
                headers=headers,
            )
            assert invited.status_code == 201
            assert invited.json()["token"]
            again = await client.post(
                "/api/v1/memberships/invitations",
                json={"email": f"invited-{suffix}@example.com"},
                headers=headers,
            )
            assert again.status_code == 409

            async with tenant_session(tenant_id) as session:
                session.add(
                    UserSession(
                        tenant_id=tenant_id,
                        membership_id=membership_id,
                        user_id=user_id,
                        refresh_token_hash=f"hash-{suffix}",
                        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
                    )
                )

            assigned = await client.put(
                f"/api/v1/memberships/{membership_id}/roles",
                json={"role_ids": [auditor_id]},
                headers=headers,
            )
            assert assigned.status_code == 200
            assert {row["role_id"] for row in assigned.json() if row["status"] == "active"} == {auditor_id}
            assert all(row["status"] == "inactive" for row in assigned.json() if row["role_id"] != auditor_id)

        # Losing a role revokes the sessions opened with it.
        async with tenant_session(tenant_id) as session:
            revoked = (
                await session.execute(
                    text("SELECT revoked_at FROM identity.user_session WHERE membership_id = :id"),
                    {"id": membership_id},
                )
            ).scalar_one()
            assert revoked is not None
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (UserSession, TenantInvitation, TenantMembershipRole, RolePermission, TenantMembership, Role, TenantSetting):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(User).where(User.id == user_id))
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_access_administration_endpoints() -> None:
    asyncio.run(_run())
