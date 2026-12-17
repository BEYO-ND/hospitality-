"""API tests for invitation acceptance.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.identity import Role, TenantInvitation, TenantMembership, TenantMembershipRole, User, UserCredential
from app.models.tenancy import Tenant
from app.services.auth import hash_password
from app.services.invitations import create_invitation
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
    inviter_id = uuid.uuid4()
    invitee_id = uuid.uuid4()
    invitee_email = f"accept-{suffix}@example.com"
    tenant_code = f"accept-{suffix}"

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=tenant_code, name="Accept Tenant", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=inviter_id, email=f"inviter-{suffix}@example.com", display_name="Inviter"))
        session.add(User(id=invitee_id, email=invitee_email, display_name="Invitee"))
        session.add(
            UserCredential(
                user_id=invitee_id,
                password_hash=hash_password("invitee-password"),
                password_changed_at=datetime.now(timezone.utc),
            )
        )
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            role = Role(tenant_id=tenant_id, code="front_desk", name="Front Desk", created_by=inviter_id)
            session.add(role)
            await session.flush()
            invitation, token = await create_invitation(
                session, tenant_id=tenant_id, email=invitee_email, initial_role_id=role.id, created_by=inviter_id
            )
            assert invitation.status == "pending"

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            wrong_password = await client.post(
                "/api/v1/auth/accept-invitation",
                json={"token": token, "tenant_code": tenant_code, "email": invitee_email, "password": "wrong"},
            )
            assert wrong_password.status_code == 401

            unknown_tenant = await client.post(
                "/api/v1/auth/accept-invitation",
                json={"token": token, "tenant_code": "no-such-tenant", "email": invitee_email, "password": "invitee-password"},
            )
            assert unknown_tenant.status_code == 401

            accepted = await client.post(
                "/api/v1/auth/accept-invitation",
                json={"token": token, "tenant_code": tenant_code, "email": invitee_email, "password": "invitee-password"},
            )
            assert accepted.status_code == 200
            body = accepted.json()
            assert body["tenant_id"] == str(tenant_id)
            assert body["email"] == invitee_email

            repeated = await client.post(
                "/api/v1/auth/accept-invitation",
                json={"token": token, "tenant_code": tenant_code, "email": invitee_email, "password": "invitee-password"},
            )
            assert repeated.status_code == 400

        async with tenant_session(tenant_id) as session:
            status = (await session.execute(text("SELECT status, accepted_at FROM identity.tenant_invitation"))).one()
            assert status.status == "accepted"
            assert status.accepted_at is not None
            membership = (await session.execute(text("SELECT status FROM identity.tenant_membership"))).scalar_one()
            assert membership == "active"
            role_count = (await session.execute(text("SELECT count(*) FROM identity.tenant_membership_role"))).scalar_one()
            assert role_count == 1
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (TenantInvitation, TenantMembershipRole, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(UserCredential).where(UserCredential.user_id == invitee_id))
            await session.execute(delete(User).where(User.id.in_([inviter_id, invitee_id])))
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_accept_invitation_endpoint() -> None:
    asyncio.run(_run())
