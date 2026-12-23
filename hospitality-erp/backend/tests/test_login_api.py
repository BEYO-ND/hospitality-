"""API tests for login and access-token authentication (R-11).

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
from app.models.identity import (
    Permission,
    Role,
    RolePermission,
    TenantMembership,
    TenantMembershipRole,
    User,
    UserCredential,
    UserSession,
)
from app.models.tenancy import Tenant
from app.services.auth import hash_password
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
    tenant1, tenant2 = uuid.uuid4(), uuid.uuid4()
    code1, code2 = f"login-api-one-{suffix}", f"login-api-two-{suffix}"
    user_id = uuid.uuid4()
    email = f"login-api-{suffix}@example.com"

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant1, code=code1, name="Login API One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=tenant2, code=code2, name="Login API Two", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=email, display_name="Login API User"))
        session.add(
            UserCredential(
                user_id=user_id,
                password_hash=hash_password("secret-password"),
                password_changed_at=datetime.now(timezone.utc),
            )
        )
        permission = (await session.execute(text("SELECT id FROM identity.permission WHERE code = 'identity.role.read'"))).scalar_one_or_none()
        if permission is None:
            row = Permission(code="identity.role.read", module_code=module_code_for("identity"))
            session.add(row)
            await session.flush()
            permission = row.id
        await session.commit()

    try:
        async with tenant_session(tenant1) as session:
            role = Role(tenant_id=tenant1, code="reader", name="Reader", created_by=user_id)
            membership1 = TenantMembership(tenant_id=tenant1, user_id=user_id, status="active", created_by=user_id)
            session.add_all([role, membership1])
            await session.flush()
            session.add(RolePermission(tenant_id=tenant1, role_id=role.id, permission_id=permission, created_by=user_id))
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant1,
                    membership_id=membership1.id,
                    role_id=role.id,
                    assigned_by=user_id,
                    assigned_at=datetime.now(timezone.utc),
                )
            )
            membership1_id = membership1.id

        async with tenant_session(tenant2) as session:
            membership2 = TenantMembership(tenant_id=tenant2, user_id=user_id, status="active", created_by=user_id)
            session.add(membership2)
            await session.flush()
            membership2_id = membership2.id

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            bad_password = await client.post(
                "/api/v1/auth/login", json={"email": email, "password": "wrong", "tenant_code": code1}
            )
            assert bad_password.status_code == 401
            async with tenant_session(tenant1) as session:
                actions = (
                    await session.execute(text("SELECT action_code FROM audit.platform_audit_log"))
                ).scalars().all()
                assert "auth.login.failed" in actions

            bad_tenant = await client.post(
                "/api/v1/auth/login", json={"email": email, "password": "secret-password", "tenant_code": "no-such-tenant"}
            )
            assert bad_tenant.status_code == 401

            # A broken audit log must not turn a failed login into a 500.
            with patch("app.main.record_audit", side_effect=RuntimeError("audit unavailable")):
                unaudited = await client.post(
                    "/api/v1/auth/login", json={"email": email, "password": "wrong", "tenant_code": code1}
                )
            assert unaudited.status_code == 401

            login = await client.post(
                "/api/v1/auth/login", json={"email": email, "password": "secret-password", "tenant_code": code1}
            )
            assert login.status_code == 200
            body = login.json()
            assert body["token_type"] == "bearer"
            assert body["tenant_id"] == str(tenant1)
            assert body["membership_id"] == str(membership1_id)
            headers = {"Authorization": f"Bearer {body['access_token']}"}

            # Performance budget: a warm login must stay far from the old
            # multi-second path (scrypt + one pooled connection + few queries).
            import time

            start = time.perf_counter()
            warm = await client.post(
                "/api/v1/auth/login", json={"email": email, "password": "secret-password", "tenant_code": code1}
            )
            elapsed = time.perf_counter() - start
            assert warm.status_code == 200
            assert elapsed < 2.5, f"login took {elapsed:.2f}s"

            permissions = await client.get("/api/v1/me/permissions", headers=headers)
            assert permissions.status_code == 200
            assert "identity.role.read" in permissions.json()

            roles = await client.get("/api/v1/roles", headers=headers)
            assert roles.status_code == 200
            assert [row["code"] for row in roles.json()] == ["reader"]

            second = await client.post(
                "/api/v1/auth/login", json={"email": email, "password": "secret-password", "tenant_code": code2}
            )
            assert second.status_code == 200
            assert second.json()["membership_id"] == str(membership2_id)
            second_headers = {"Authorization": f"Bearer {second.json()['access_token']}"}
            no_roles = await client.get("/api/v1/me/permissions", headers=second_headers)
            assert no_roles.status_code == 200
            assert no_roles.json() == []

            # Refresh rotates the opaque refresh token.
            refreshed = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": body["refresh_token"], "tenant_code": code1}
            )
            assert refreshed.status_code == 200
            new_body = refreshed.json()
            assert new_body["refresh_token"] != body["refresh_token"]
            new_headers = {"Authorization": f"Bearer {new_body['access_token']}"}
            assert (await client.get("/api/v1/me/permissions", headers=new_headers)).status_code == 200

            reused = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": body["refresh_token"], "tenant_code": code1}
            )
            assert reused.status_code == 401

            wrong_tenant = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": new_body["refresh_token"], "tenant_code": code2}
            )
            assert wrong_tenant.status_code == 401

            # Expired sessions are rejected.
            async with tenant_session(tenant2) as session:
                await session.execute(
                    text(
                        "UPDATE identity.user_session "
                        "SET created_at = now() - interval '2 hours', expires_at = now() - interval '1 hour'"
                    )
                )
            expired = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": second.json()["refresh_token"], "tenant_code": code2}
            )
            assert expired.status_code == 401

            # Reuse detection revoked the whole family: the rotated token and its
            # access token are dead as well.
            assert (await client.get("/api/v1/me/permissions", headers=new_headers)).status_code == 401
            after_reuse = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": new_body["refresh_token"], "tenant_code": code1}
            )
            assert after_reuse.status_code == 401

            # Logout revokes the current session.
            third = await client.post(
                "/api/v1/auth/login", json={"email": email, "password": "secret-password", "tenant_code": code1}
            )
            assert third.status_code == 200
            third_headers = {"Authorization": f"Bearer {third.json()['access_token']}"}
            logout = await client.post("/api/v1/auth/logout", headers=third_headers)
            assert logout.status_code == 204
            assert (await client.get("/api/v1/me/permissions", headers=third_headers)).status_code == 401
            after_logout = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": third.json()["refresh_token"], "tenant_code": code1}
            )
            assert after_logout.status_code == 401

            # Tenant switching: list mine, open a session in another tenant, kill the old one.
            fourth = await client.post(
                "/api/v1/auth/login", json={"email": email, "password": "secret-password", "tenant_code": code1}
            )
            fourth_headers = {"Authorization": f"Bearer {fourth.json()['access_token']}"}
            mine = await client.get("/api/v1/auth/my-tenants", headers=fourth_headers)
            assert mine.status_code == 200
            assert {row["tenant_id"] for row in mine.json()} >= {str(tenant1), str(tenant2)}

            switched = await client.post(
                "/api/v1/auth/switch-tenant", json={"tenant_id": str(tenant2)}, headers=fourth_headers
            )
            assert switched.status_code == 200, switched.text
            assert switched.json()["tenant_id"] == str(tenant2)
            assert switched.json()["membership_id"] == str(membership2_id)
            stale = await client.get("/api/v1/me/permissions", headers=fourth_headers)
            assert stale.status_code == 401

            switched_headers = {"Authorization": f"Bearer {switched.json()['access_token']}"}
            same_tenant = await client.post(
                "/api/v1/auth/switch-tenant", json={"tenant_id": str(tenant2)}, headers=switched_headers
            )
            assert same_tenant.status_code == 400
            unknown_tenant = await client.post(
                "/api/v1/auth/switch-tenant", json={"tenant_id": str(uuid.uuid4())}, headers=switched_headers
            )
            assert unknown_tenant.status_code == 403

            # A locked account is audited as a lockout, not a generic failure.
            async with get_session_factory()() as session:
                await session.execute(
                    text("UPDATE identity.user_credential SET locked_until = now() + interval '1 hour' WHERE user_id = :id"),
                    {"id": user_id},
                )
                await session.commit()
            locked = await client.post(
                "/api/v1/auth/login", json={"email": email, "password": "secret-password", "tenant_code": code1}
            )
            assert locked.status_code == 401
            async with tenant_session(tenant1) as session:
                actions = (
                    await session.execute(text("SELECT action_code FROM audit.platform_audit_log"))
                ).scalars().all()
                assert "auth.login.locked" in actions
    finally:
        for tenant_id in (tenant1, tenant2):
            async with tenant_session(tenant_id) as session:
                await session.execute(
                    text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable")
                )
                await session.execute(
                    text("DELETE FROM audit.platform_audit_log WHERE tenant_id = :id"), {"id": tenant_id}
                )
                await session.execute(
                    text("ALTER TABLE audit.platform_audit_log ENABLE TRIGGER trg_platform_audit_log_immutable")
                )
                for model in (TenantMembershipRole, RolePermission, UserSession, TenantMembership, Role):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(UserCredential).where(UserCredential.user_id == user_id))
            await session.execute(delete(User).where(User.id == user_id))
            await session.execute(delete(Tenant).where(Tenant.id.in_([tenant1, tenant2])))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_login_and_bearer_authentication() -> None:
    asyncio.run(_run())
