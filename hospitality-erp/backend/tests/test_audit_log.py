"""Tests for the append-only audit log.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone

import httpx
import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import DBAPIError

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.audit import PlatformAuditLog
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.tenancy import Tenant
from app.services.audit import record_audit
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
    user_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"aud-{suffix}", name="Audit", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"aud-{suffix}@example.com", display_name="Audit User"))
        permission = (await session.execute(text("SELECT id FROM identity.permission WHERE code = 'audit.read'"))).scalar_one_or_none()
        if permission is None:
            row = Permission(code="audit.read", module_code=module_code_for("audit"))
            session.add(row)
            await session.flush()
            permission = row.id
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            await record_audit(session, tenant_id=tenant_id, action_code="tenant.settings.change", actor_id=user_id, details={"key": "theme"})
            await record_audit(session, tenant_id=tenant_id, action_code="role.created", actor_id=user_id, result="failure")

        with pytest.raises(DBAPIError):
            async with tenant_session(tenant_id) as session:
                await session.execute(text("UPDATE audit.platform_audit_log SET action_code = 'edited'"))

        with pytest.raises(DBAPIError):
            async with tenant_session(tenant_id) as session:
                await session.execute(text("DELETE FROM audit.platform_audit_log"))

        async with tenant_session(tenant_id) as session:
            role = Role(tenant_id=tenant_id, code="auditor", name="Auditor", created_by=user_id)
            membership = TenantMembership(tenant_id=tenant_id, user_id=user_id, status="active", created_by=user_id)
            session.add_all([role, membership])
            await session.flush()
            session.add(RolePermission(tenant_id=tenant_id, role_id=role.id, permission_id=permission, created_by=user_id))
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=membership.id,
                    role_id=role.id,
                    assigned_by=user_id,
                    assigned_at=datetime.now(timezone.utc),
                )
            )
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            rows = await client.get("/api/v1/audit-log", headers=headers)
            assert rows.status_code == 200
            assert {row["action_code"] for row in rows.json()} == {"tenant.settings.change", "role.created"}
            limited = await client.get("/api/v1/audit-log?limit=1", headers=headers)
            assert len(limited.json()) == 1
    finally:
        async with tenant_session(tenant_id) as session:
            # The audit log is append-only by design; test cleanup disables the guard transactionally.
            await session.execute(text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(delete(PlatformAuditLog).where(PlatformAuditLog.tenant_id == tenant_id))
            await session.execute(text("ALTER TABLE audit.platform_audit_log ENABLE TRIGGER trg_platform_audit_log_immutable"))
            for model in (TenantMembershipRole, RolePermission, TenantMembership, Role):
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


def test_audit_log_append_only() -> None:
    asyncio.run(_run())
