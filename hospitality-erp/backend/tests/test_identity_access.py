"""Integration test: membership, role and permission isolation.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.identity import (
    Permission,
    Role,
    RolePermission,
    TenantMembership,
    TenantMembershipRole,
    User,
)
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
    t1, t2 = uuid.uuid4(), uuid.uuid4()
    u1, u2 = uuid.uuid4(), uuid.uuid4()

    async with get_session_factory()() as session:
        for tenant_id, label in ((t1, "one"), (t2, "two")):
            session.add(Tenant(id=tenant_id, code=f"acc-{label}-{suffix}", name=f"Access {label}", region_code="eu-west", currency_code="EUR"))
        for user_id, label in ((u1, "one"), (u2, "two")):
            session.add(User(id=user_id, email=f"access-{label}-{suffix}@example.com", display_name=f"Access {label}"))
        permission = Permission(code=f"pms.reservation.read.{suffix}", module_code=module_code_for("pms"))
        session.add(permission)
        await session.commit()
        permission_id = permission.id

    role1 = role2 = membership1 = membership2 = None
    try:
        async with tenant_session(t1) as session:
            role1 = Role(tenant_id=t1, code="manager", name="Manager", created_by=u1)
            membership1 = TenantMembership(tenant_id=t1, user_id=u1, status="active", created_by=u1)
            session.add_all([role1, membership1])
            await session.flush()
            session.add(RolePermission(tenant_id=t1, role_id=role1.id, permission_id=permission_id, created_by=u1))
            session.add(
                TenantMembershipRole(
                    tenant_id=t1,
                    membership_id=membership1.id,
                    role_id=role1.id,
                    assigned_by=u1,
                    assigned_at=datetime.now(timezone.utc),
                )
            )

        async with tenant_session(t2) as session:
            role2 = Role(tenant_id=t2, code="manager", name="Manager", created_by=u2)
            membership2 = TenantMembership(tenant_id=t2, user_id=u2, status="active", created_by=u2)
            session.add_all([role2, membership2])
            await session.flush()

        async with tenant_session(t1) as session:
            roles = (await session.execute(text("SELECT code FROM identity.role"))).scalars().all()
            assert roles == ["manager"]
            memberships = (await session.execute(text("SELECT count(*) FROM identity.tenant_membership"))).scalar_one()
            assert memberships == 1

        async with tenant_session(t2) as session:
            roles = (await session.execute(text("SELECT code FROM identity.role"))).scalars().all()
            assert roles == ["manager"]
            memberships = (await session.execute(text("SELECT count(*) FROM identity.tenant_membership"))).scalar_one()
            assert memberships == 1

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    TenantMembershipRole(
                        tenant_id=t1,
                        membership_id=membership1.id,
                        role_id=role2.id,
                        assigned_by=u1,
                        assigned_at=datetime.now(timezone.utc),
                    )
                )
                await session.flush()
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (TenantMembershipRole, RolePermission, TenantMembership, Role):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(Permission).where(Permission.id == permission_id))
            await session.execute(delete(User).where(User.id.in_([u1, u2])))
            await session.execute(delete(Tenant).where(Tenant.id.in_([t1, t2])))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_membership_role_and_permission_isolation() -> None:
    asyncio.run(_run())
