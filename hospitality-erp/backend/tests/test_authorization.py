"""API tests for permission enforcement.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone
from unittest.mock import patch

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.tenancy import Tenant
from app.services.modules import module_code_for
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
    tenant_id = uuid.uuid4()
    user_with_role = uuid.uuid4()
    user_without_role = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"auth-{suffix}", name="Auth Tenant", region_code="eu-west", currency_code="EUR"))
        for user_id, label in ((user_with_role, "with"), (user_without_role, "without")):
            session.add(User(id=user_id, email=f"auth-{label}-{suffix}@example.com", display_name=f"Auth {label}"))
        permission = (
            await session.execute(text("SELECT id FROM identity.permission WHERE code = 'identity.role.read'"))
        ).scalar_one_or_none()
        if permission is None:
            row = Permission(code="identity.role.read", module_code=module_code_for("identity"))
            session.add(row)
            await session.flush()
            permission = row.id
        await session.commit()
        permission_id = permission

    try:
        async with tenant_session(tenant_id) as session:
            role = Role(tenant_id=tenant_id, code="reader", name="Reader", created_by=user_with_role)
            membership_with = TenantMembership(
                tenant_id=tenant_id, user_id=user_with_role, status="active", created_by=user_with_role
            )
            membership_without = TenantMembership(
                tenant_id=tenant_id, user_id=user_without_role, status="active", created_by=user_with_role
            )
            session.add_all([role, membership_with, membership_without])
            await session.flush()
            session.add(RolePermission(tenant_id=tenant_id, role_id=role.id, permission_id=permission_id, created_by=user_with_role))
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=membership_with.id,
                    role_id=role.id,
                    assigned_by=user_with_role,
                    assigned_at=datetime.now(timezone.utc),
                )
            )
            membership_with_id = membership_with.id
            membership_without_id = membership_without.id

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            headers = {"X-Tenant-Id": str(tenant_id)}
            missing = await client.get("/api/v1/roles", headers=headers)
            assert missing.status_code == 401

            denied = await client.get(
                "/api/v1/roles", headers={**headers, "X-Membership-Id": str(membership_without_id)}
            )
            assert denied.status_code == 403

            async with tenant_session(tenant_id) as session:
                denial = (
                    await session.execute(
                        text(
                            "SELECT actor_id, details FROM audit.platform_audit_log "
                            "WHERE action_code = 'access.denied'"
                        )
                    )
                ).one()
                assert denial.actor_id == user_without_role
                assert denial.details == {"permission": "identity.role.read"}

            # A broken audit log must not hide the denial.
            with patch("app.dependencies.record_audit", side_effect=RuntimeError("audit unavailable")):
                still_denied = await client.get(
                    "/api/v1/roles", headers={**headers, "X-Membership-Id": str(membership_without_id)}
                )
            assert still_denied.status_code == 403

            allowed = await client.get(
                "/api/v1/roles", headers={**headers, "X-Membership-Id": str(membership_with_id)}
            )
            assert allowed.status_code == 200
            assert [row["code"] for row in allowed.json()] == ["reader"]

            permissions = await client.get(
                "/api/v1/me/permissions", headers={**headers, "X-Membership-Id": str(membership_with_id)}
            )
            assert permissions.status_code == 200
            assert permissions.json() == ["identity.role.read"]
    finally:
        async with tenant_session(tenant_id) as session:
            await session.execute(
                text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable")
            )
            await session.execute(text("DELETE FROM audit.platform_audit_log WHERE tenant_id = :id"), {"id": tenant_id})
            await session.execute(
                text("ALTER TABLE audit.platform_audit_log ENABLE TRIGGER trg_platform_audit_log_immutable")
            )
            for model in (TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(User).where(User.id.in_([user_with_role, user_without_role])))
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_permission_enforcement() -> None:
    asyncio.run(_run())
