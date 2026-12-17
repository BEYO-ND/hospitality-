"""Tests for the tenant invitation flow.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.identity import Role, TenantInvitation, TenantMembership, TenantMembershipRole, User
from app.models.tenancy import Tenant
from app.services.auth import hash_token
from app.services.invitations import (
    InvitationEmailMismatch,
    InvitationExpired,
    InvitationNotFound,
    accept_invitation,
    create_invitation,
)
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
    admin_id = uuid.uuid4()
    invitee_id = uuid.uuid4()
    other_id = uuid.uuid4()
    invitee_email = f"invitee-{suffix}@example.com"

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"inv-{suffix}", name="Invite Tenant", region_code="eu-west", currency_code="EUR"))
        for user_id, email, name in (
            (admin_id, f"admin-{suffix}@example.com", "Admin"),
            (invitee_id, invitee_email, "Invitee"),
            (other_id, f"other-{suffix}@example.com", "Other"),
        ):
            session.add(User(id=user_id, email=email, display_name=name))
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            role = Role(tenant_id=tenant_id, code="front_desk", name="Front Desk", created_by=admin_id)
            session.add(role)
            await session.flush()
            role_id = role.id
            invitation, token = await create_invitation(
                session, tenant_id=tenant_id, email=invitee_email, initial_role_id=role_id, created_by=admin_id
            )
            assert invitation.token_hash == hash_token(token)
            assert invitation.token_hash != token

        async with tenant_session(tenant_id) as session:
            with pytest.raises(IntegrityError):
                await create_invitation(
                    session, tenant_id=tenant_id, email=invitee_email, initial_role_id=None, created_by=admin_id
                )
                await session.flush()
            await session.rollback()

        async with tenant_session(tenant_id) as session:
            with pytest.raises(InvitationEmailMismatch):
                await accept_invitation(session, token=token, user_id=other_id)
            await session.rollback()

        async with tenant_session(tenant_id) as session:
            membership = await accept_invitation(session, token=token, user_id=invitee_id)
            assert membership.status == "active"
            membership_id = membership.id

        async with tenant_session(tenant_id) as session:
            roles = (await session.execute(text("SELECT role_id FROM identity.tenant_membership_role"))).scalars().all()
            assert roles == [role_id]
            invitation_status = (await session.execute(text("SELECT status, accepted_at FROM identity.tenant_invitation"))).one()
            assert invitation_status.status == "accepted"
            assert invitation_status.accepted_at is not None

        async with tenant_session(tenant_id) as session:
            with pytest.raises(InvitationNotFound):
                await accept_invitation(session, token=token, user_id=invitee_id)
            await session.rollback()

        async with tenant_session(tenant_id) as session:
            expired_invite, expired_token = await create_invitation(
                session, tenant_id=tenant_id, email=f"expired-{suffix}@example.com", initial_role_id=None, created_by=admin_id
            )
            now = datetime.now(timezone.utc)
            expired_invite.created_at = now - timedelta(days=2)
            expired_invite.expires_at = now - timedelta(days=1)
            await session.flush()
        async with tenant_session(tenant_id) as session:
            with pytest.raises(InvitationExpired):
                await accept_invitation(session, token=expired_token, user_id=other_id)
            await session.rollback()
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (TenantInvitation, TenantMembershipRole, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(User).where(User.id.in_([admin_id, invitee_id, other_id])))
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_invitation_flow() -> None:
    asyncio.run(_run())
