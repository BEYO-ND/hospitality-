"""Tests for password verification, lockout and session lifecycle (R-11).

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.models.identity import TenantMembership, User, UserCredential, UserSession
from app.models.tenancy import Tenant
from app.services.access_admin import set_membership_status
from app.services.auth import (
    InvalidPassword,
    authenticate,
    change_password,
    create_session,
    hash_password,
    hash_token,
    resolve_refresh_token,
    revoke_all_for_membership,
    revoke_all_sessions_for_user,
    revoke_session,
    rotate_refresh_token,
    verify_password,
)
from app.tenant_context import tenant_session


def test_password_hash_round_trip() -> None:
    stored = hash_password("correct horse battery staple")
    assert stored.startswith("scrypt$")
    assert verify_password("correct horse battery staple", stored)
    assert not verify_password("wrong", stored)
    assert not verify_password("correct horse battery staple", "not-a-hash")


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
    email = f"login-{suffix}@example.com"

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"login-{suffix}", name="Login Tenant", region_code="eu-west", currency_code="EUR"))
        user = User(id=user_id, email=email, display_name="Login User")
        session.add(user)
        session.add(
            UserCredential(
                user_id=user_id,
                password_hash=hash_password("secret-password"),
                password_changed_at=datetime.now(timezone.utc),
            )
        )
        await session.commit()

    try:
        async with get_session_factory()() as session:
            assert await authenticate(session, email=email, password="wrong") is None
            await session.commit()

        async with get_session_factory()() as session:
            credential = (await session.execute(text("SELECT failed_attempts, locked_until FROM identity.user_credential WHERE user_id = :id"), {"id": user_id})).one()
            assert credential.failed_attempts == 1
            assert credential.locked_until is None

            for _ in range(4):
                assert await authenticate(session, email=email, password="wrong") is None
            await session.commit()

        async with get_session_factory()() as session:
            locked = (await session.execute(text("SELECT locked_until FROM identity.user_credential WHERE user_id = :id"), {"id": user_id})).scalar_one()
            assert locked is not None and locked > datetime.now(timezone.utc)
            assert await authenticate(session, email=email, password="secret-password") is None
            await session.rollback()

        async with get_session_factory()() as session:
            await session.execute(text("UPDATE identity.user_credential SET locked_until = NULL WHERE user_id = :id"), {"id": user_id})
            await session.commit()

        async with get_session_factory()() as session:
            user = await authenticate(session, email=email.upper(), password="secret-password")
            assert user is not None and user.id == user_id
            await session.commit()

        async with tenant_session(tenant_id) as session:
            membership = TenantMembership(tenant_id=tenant_id, user_id=user_id, status="active", created_by=user_id)
            session.add(membership)
            await session.flush()
            membership_id = membership.id

        async with tenant_session(tenant_id) as session:
            row, token = await create_session(session, tenant_id=tenant_id, membership_id=membership_id, user_id=user_id)
            session_id = row.id
            assert row.refresh_token_hash == hash_token(token)
            assert row.refresh_token_hash != token

        async with tenant_session(tenant_id) as session:
            await revoke_session(session, session_id)

        async with tenant_session(tenant_id) as session:
            revoked = (await session.execute(text("SELECT revoked_at FROM identity.user_session WHERE id = :id"), {"id": session_id})).scalar_one()
            assert revoked is not None

        async with tenant_session(tenant_id) as session:
            row, _ = await create_session(session, tenant_id=tenant_id, membership_id=membership_id, user_id=user_id)
        async with tenant_session(tenant_id) as session:
            revoked_count = await revoke_all_for_membership(session, membership_id)
            assert revoked_count == 1
            remaining = (await session.execute(text("SELECT count(*) FROM identity.user_session WHERE revoked_at IS NULL"))).scalar_one()
            assert remaining == 0

        async with tenant_session(tenant_id) as session:
            await create_session(session, tenant_id=tenant_id, membership_id=membership_id, user_id=user_id)

        async with get_session_factory()() as session:
            with pytest.raises(InvalidPassword):
                await change_password(
                    session, user_id=user_id, current_password="wrong", new_password="new-secret-password"
                )
            with pytest.raises(ValueError, match="must differ"):
                await change_password(
                    session, user_id=user_id, current_password="secret-password", new_password="secret-password"
                )
            await change_password(
                session, user_id=user_id, current_password="secret-password", new_password="new-secret-password"
            )
            await session.commit()

        async with get_session_factory()() as session:
            assert await authenticate(session, email=email, password="secret-password") is None
            assert await authenticate(session, email=email, password="new-secret-password") is not None
            await session.commit()

        assert await revoke_all_sessions_for_user(user_id) >= 1
        async with tenant_session(tenant_id) as session:
            remaining = (await session.execute(text("SELECT count(*) FROM identity.user_session WHERE revoked_at IS NULL"))).scalar_one()
            assert remaining == 0

        async with tenant_session(tenant_id) as session:
            row, token = await create_session(session, tenant_id=tenant_id, membership_id=membership_id, user_id=user_id)
            family_id = row.id
        async with tenant_session(tenant_id) as session:
            found, reused = await resolve_refresh_token(session, token)
            assert found is not None and reused is False
            rotated = await rotate_refresh_token(session, found)
        async with tenant_session(tenant_id) as session:
            found, reused = await resolve_refresh_token(session, token)
            assert found is None and reused is True
        async with tenant_session(tenant_id) as session:
            revoked = (
                await session.execute(text("SELECT revoked_at FROM identity.user_session WHERE id = :id"), {"id": family_id})
            ).scalar_one()
            assert revoked is not None
            found, reused = await resolve_refresh_token(session, rotated)
            assert found is None and reused is False

        async with tenant_session(tenant_id) as session:
            await create_session(session, tenant_id=tenant_id, membership_id=membership_id, user_id=user_id)

        async with tenant_session(tenant_id) as session:
            membership, revoked = await set_membership_status(
                session,
                tenant_id=tenant_id,
                membership_id=membership_id,
                status_value="suspended",
                actor_id=uuid.uuid4(),
            )
            assert membership.status == "suspended"
            assert revoked == 1
    finally:
        async with tenant_session(tenant_id) as session:
            await session.execute(delete(UserSession).where(UserSession.tenant_id == tenant_id))
            await session.execute(delete(TenantMembership).where(TenantMembership.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(UserCredential).where(UserCredential.user_id == user_id))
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


def test_login_lockout_and_sessions() -> None:
    asyncio.run(_run())
