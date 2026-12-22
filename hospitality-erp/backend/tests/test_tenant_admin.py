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
    Permission,
    Role,
    RolePermission,
    TenantInvitation,
    TenantMembership,
    TenantMembershipRole,
    User,
    UserCredential,
)
from app.models.organization import Department, Organization, Property
from app.models.platform import PlatformAdmin
from app.models.tenancy import Tenant
from app.services.modules import module_code_for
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
    staff_user_id = None
    manager_user_id = None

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

            staff_email = f"staff-{suffix}@example.com"
            created_user = await client.post(
                "/api/v1/users",
                json={
                    "email": staff_email,
                    "password": "staff-password",
                    "display_name": "Staff One",
                    "role_ids": [admin_role_id],
                    "job_title": "Front desk agent",
                },
                headers=tenant_headers,
            )
            assert created_user.status_code == 201, created_user.text
            staff_user_id = created_user.json()["user_id"]
            staff_membership = created_user.json()["membership_id"]
            assert created_user.json()["roles"] == [admin_role_id]

            invalid_department = await client.post(
                "/api/v1/users",
                json={
                    "email": f"bad-dept-{suffix}@example.com",
                    "password": "staff-password",
                    "department_id": str(uuid.uuid4()),
                },
                headers=tenant_headers,
            )
            assert invalid_department.status_code == 409

            detail = await client.get(f"/api/v1/users/{staff_membership}", headers=tenant_headers)
            assert detail.status_code == 200
            assert detail.json()["email"] == staff_email
            assert detail.json()["job_title"] == "Front desk agent"

            duplicate_user = await client.post(
                "/api/v1/users",
                json={"email": staff_email, "password": "another-password"},
                headers=tenant_headers,
            )
            assert duplicate_user.status_code == 409

            renamed_user = await client.put(
                f"/api/v1/users/{staff_membership}",
                json={"display_name": "Staff Renamed"},
                headers=tenant_headers,
            )
            assert renamed_user.status_code == 200
            assert renamed_user.json()["display_name"] == "Staff Renamed"

            reset = await client.post(
                f"/api/v1/users/{staff_membership}/reset-password",
                json={"new_password": "temporary-password"},
                headers=tenant_headers,
            )
            assert reset.status_code == 200
            assert reset.json()["must_change_password"] is True

            audit_log = await client.get("/api/v1/audit-log", headers=tenant_headers)
            assert audit_log.status_code == 200
            entries = audit_log.json()
            assert any(row["action_code"] == "identity.user.created" for row in entries)
            assert all("details" in row for row in entries)

            # Manager scoping: a membership with a department only manages that department.
            async with tenant_session(tenant_id) as session:
                org = Organization(
                    tenant_id=tenant_id, code="org", name="Org", organization_type="operating",
                    created_by=uuid.UUID(tenant_admin_user_id),
                )
                session.add(org)
                await session.flush()
                prop = Property(
                    tenant_id=tenant_id, organization_id=org.id, code="P1", name="P1", property_type="hotel",
                    created_by=uuid.UUID(tenant_admin_user_id),
                )
                session.add(prop)
                await session.flush()
                front = Department(
                    tenant_id=tenant_id, property_id=prop.id, code="FO", name="Front Office",
                    department_type="front_office",
                )
                house = Department(
                    tenant_id=tenant_id, property_id=prop.id, code="HK", name="Housekeeping",
                    department_type="housekeeping",
                )
                session.add_all([front, house])
                await session.flush()
                front_id, house_id = front.id, house.id

            manager_email = f"manager-{suffix}@example.com"
            manager = await client.post(
                "/api/v1/users",
                json={
                    "email": manager_email,
                    "password": "manager-password",
                    "display_name": "Front Office Manager",
                    "role_ids": [admin_role_id],
                    "department_id": str(front_id),
                    "job_title": "Manager",
                },
                headers=tenant_headers,
            )
            assert manager.status_code == 201, manager.text
            manager_user_id = manager.json()["user_id"]
            manager_membership = manager.json()["membership_id"]

            other = await client.post(
                "/api/v1/users",
                json={
                    "email": f"hk-{suffix}@example.com",
                    "password": "housekeeping-password",
                    "role_ids": [admin_role_id],
                    "department_id": str(house_id),
                },
                headers=tenant_headers,
            )
            assert other.status_code == 201, other.text
            other_membership = other.json()["membership_id"]

            manager_headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": manager_membership}
            scoped_list = await client.get("/api/v1/memberships", headers=manager_headers)
            scoped_ids = {row["id"] for row in scoped_list.json()}
            assert manager_membership in scoped_ids
            assert other_membership not in scoped_ids
            hidden = await client.get(f"/api/v1/users/{other_membership}", headers=manager_headers)
            assert hidden.status_code == 404
            visible_to_admin = await client.get(f"/api/v1/users/{other_membership}", headers=tenant_headers)
            assert visible_to_admin.status_code == 200

            stats = await client.get("/api/v1/users/stats", headers=tenant_headers)
            assert stats.status_code == 200
            assert stats.json()["total"] >= 2
            assert stats.json()["active"] >= 2

            # Nobody can grant a role that carries permissions they lack.
            async with tenant_session(tenant_id) as session:
                privileged = Role(tenant_id=tenant_id, code="super", name="Super", created_by=uuid.UUID(tenant_admin_user_id))
                session.add(privileged)
                await session.flush()
                secret = Permission(code=f"secret.perm.{suffix}", module_code=module_code_for("identity"))
                session.add(secret)
                await session.flush()
                session.add(
                    RolePermission(
                        tenant_id=tenant_id,
                        role_id=privileged.id,
                        permission_id=secret.id,
                        created_by=uuid.UUID(tenant_admin_user_id),
                    )
                )
                privileged_id = privileged.id
            escalation = await client.put(
                f"/api/v1/memberships/{staff_membership}/roles",
                json={"role_ids": [str(privileged_id)]},
                headers=tenant_headers,
            )
            assert escalation.status_code == 403

            # Tenant isolation: a membership of tenant A cannot act on tenant B.
            other_tenant = uuid.uuid4()
            async with get_session_factory()() as session:
                session.add(
                    Tenant(id=other_tenant, code=f"other-{suffix}", name="Other", region_code="eu-west", currency_code="EUR")
                )
                await session.commit()
            try:
                cross = await client.get(
                    f"/api/v1/users/{staff_membership}",
                    headers={"X-Tenant-Id": str(other_tenant), "X-Membership-Id": body["membership_id"]},
                )
                assert cross.status_code == 401
            finally:
                async with get_session_factory()() as session:
                    await session.execute(delete(Tenant).where(Tenant.id == other_tenant))
                    await session.commit()

            invitation = await client.post(
                "/api/v1/memberships/invitations",
                json={"email": f"invited-{suffix}@example.com"},
                headers=tenant_headers,
            )
            assert invitation.status_code == 201, invitation.text
            invitation_id = invitation.json()["invitation_id"]
            pending = await client.get("/api/v1/memberships/invitations", headers=tenant_headers)
            assert [row["id"] for row in pending.json()] == [invitation_id]
            revoked = await client.post(
                f"/api/v1/memberships/invitations/{invitation_id}/revoke", headers=tenant_headers
            )
            assert revoked.status_code == 200
            assert revoked.json()["status"] == "revoked"
            repeated = await client.post(
                f"/api/v1/memberships/invitations/{invitation_id}/revoke", headers=tenant_headers
            )
            assert repeated.status_code == 409
            assert (await client.get("/api/v1/memberships/invitations", headers=tenant_headers)).json() == []

            # Role permission editor: cannot grant what you do not hold.
            async with tenant_session(tenant_id) as session:
                extra = Permission(code=f"secret.role.{suffix}", module_code=module_code_for("identity"))
                session.add(extra)
                await session.flush()
                extra_id = extra.id
            denied_permissions = await client.put(
                f"/api/v1/roles/{admin_role_id}/permissions",
                json={"permission_ids": [str(extra_id)]},
                headers=tenant_headers,
            )
            assert denied_permissions.status_code == 403

            async with get_session_factory()() as session:
                read_permission = (
                    await session.execute(text("SELECT id FROM identity.permission WHERE code = 'identity.role.read'"))
                ).scalar_one()
            updated_permissions = await client.put(
                f"/api/v1/roles/{admin_role_id}/permissions",
                json={"permission_ids": [str(read_permission)]},
                headers=tenant_headers,
            )
            assert updated_permissions.status_code == 200, updated_permissions.text
            assert updated_permissions.json()["permission_ids"] == [str(read_permission)]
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
            for model in (Department, Property, Organization):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            for model in (TenantInvitation, TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            user_ids = [platform_user]
            if tenant_admin_user_id:
                user_ids.append(uuid.UUID(tenant_admin_user_id))
            if staff_user_id:
                user_ids.append(uuid.UUID(staff_user_id))
            if manager_user_id:
                user_ids.append(uuid.UUID(manager_user_id))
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
