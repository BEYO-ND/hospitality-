"""API tests for platform administration.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid

import httpx
import pytest
from sqlalchemy import delete, select, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.audit import PlatformAuditLog
from app.models.identity import User
from app.models.platform import Module, Plan, PlanModule, PlatformAdmin
from app.models.tenancy import Tenant
from app.services.tokens import create_access_token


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

            me = await client.get("/api/v1/platform/me", headers=admin_headers)
            assert me.status_code == 200
            assert me.json() == {"is_platform_admin": True}
            assert (await client.get("/api/v1/platform/me", headers=user_headers)).status_code == 403
            assert (await client.get("/api/v1/platform/me")).status_code == 401

            users = await client.get("/api/v1/platform/users", headers=admin_headers)
            assert users.status_code == 200
            assert {row["id"] for row in users.json()} >= {str(admin_user), str(ordinary_user)}
            assert (await client.get("/api/v1/platform/users", headers=user_headers)).status_code == 403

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

            stats = await client.get("/api/v1/platform/stats", headers=admin_headers)
            assert stats.status_code == 200
            payload = stats.json()
            assert payload["users"]["total"] >= 2
            assert payload["platform_admins"]["active"] >= 1
            assert payload["tenants"].get("trial", 0) >= 1
            forbidden_stats = await client.get("/api/v1/platform/stats", headers=user_headers)
            assert forbidden_stats.status_code == 403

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

            plan = await client.post(
                "/api/v1/platform/plans",
                json={"code": f"plan-{suffix}", "name": "Starter", "billing_interval": "monthly"},
                headers=admin_headers,
            )
            assert plan.status_code == 201
            duplicate_plan = await client.post(
                "/api/v1/platform/plans",
                json={"code": f"plan-{suffix}", "name": "Starter", "billing_interval": "monthly"},
                headers=admin_headers,
            )
            assert duplicate_plan.status_code == 409
            module = await client.post(
                "/api/v1/platform/modules",
                json={"code": f"mod-{suffix}", "name": "Extra module"},
                headers=admin_headers,
            )
            assert module.status_code == 201
            link = await client.post(
                f"/api/v1/platform/plans/{plan.json()['id']}/modules",
                json={"module_id": module.json()["id"]},
                headers=admin_headers,
            )
            assert link.status_code == 201
            duplicate_link = await client.post(
                f"/api/v1/platform/plans/{plan.json()['id']}/modules",
                json={"module_id": module.json()["id"]},
                headers=admin_headers,
            )
            assert duplicate_link.status_code == 409
            plans = await client.get("/api/v1/platform/plans", headers=admin_headers)
            assert any(row["code"] == f"plan-{suffix}" for row in plans.json())
            modules = await client.get("/api/v1/platform/modules", headers=admin_headers)
            assert any(row["code"] == f"mod-{suffix}" for row in modules.json())

        async with get_session_factory()() as session:
            await session.execute(delete(PlanModule).where(PlanModule.plan_id.in_(select(Plan.id).where(Plan.code == f"plan-{suffix}"))))
            await session.execute(delete(Plan).where(Plan.code == f"plan-{suffix}"))
            await session.execute(delete(Module).where(Module.code == f"mod-{suffix}"))
            await session.commit()
        async with get_session_factory()() as session:
            # Platform-scope audit rows are outside the tenant policy; read as owner.
            await session.execute(text("ALTER TABLE audit.platform_audit_log NO FORCE ROW LEVEL SECURITY"))
            audit_rows = (
                await session.execute(
                    text(
                        "SELECT action_code FROM audit.platform_audit_log "
                        "WHERE actor_id = :actor ORDER BY performed_at"
                    ),
                    {"actor": admin_user},
                )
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
            await session.execute(delete(PlanModule).where(PlanModule.plan_id.in_(select(Plan.id).where(Plan.code == f"plan-{suffix}"))))
            await session.execute(delete(Plan).where(Plan.code == f"plan-{suffix}"))
            await session.execute(delete(Module).where(Module.code == f"mod-{suffix}"))
            await session.commit()
        async with get_session_factory()() as session:
            # Platform-scope audit rows are outside the tenant policy; cleanup lifts the
            # guard and the force flag transactionally, then restores both.
            await session.execute(text("ALTER TABLE audit.platform_audit_log NO FORCE ROW LEVEL SECURITY"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(delete(PlatformAuditLog).where(PlatformAuditLog.actor_id == admin_user))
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
