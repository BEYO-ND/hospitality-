"""Authentication and session services (R-11).

Password hashing is pluggable (`app.security.passwords`): the stored value names
its scheme, so a new hasher never breaks old hashes. Refresh tokens are random
and stored only as SHA-256 hashes.
"""
import hashlib
import logging
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session_factory
from app.models.identity import TenantMembership, User, UserCredential, UserSession
from app.models.tenancy import Tenant
from app.security.passwords import hash_password, verify_password, verify_password_async
from app.settings import get_settings
from app.tenant_context import tenant_session

__all__ = ["hash_password", "verify_password", "authenticate", "create_session", "revoke_session", "resolve_refresh_token", "rotate_refresh_token", "revoke_all_for_membership", "hash_token"]

logger = logging.getLogger(__name__)
_REFRESH_HISTORY_LIMIT = 20


class InvalidPassword(Exception):
    """The supplied current password does not match the stored credential."""


async def authenticate(session: AsyncSession, *, email: str, password: str) -> User | None:
    """Verify credentials. Resets counters on success, increments and locks on failure."""
    settings = get_settings()
    # One round trip: user + credential together.
    row = (
        await session.execute(
            select(User, UserCredential)
            .join(UserCredential, UserCredential.user_id == User.id)
            .where(func.lower(User.email) == email.strip().lower())
        )
    ).first()
    if row is None:
        return None
    user, credential = row
    if user.status != "active":
        return None
    now = datetime.now(timezone.utc)
    if credential.locked_until is not None and credential.locked_until > now:
        return None
    if not await verify_password_async(password, credential.password_hash):
        credential.failed_attempts += 1
        if credential.failed_attempts >= settings.max_failed_attempts:
            credential.locked_until = now + timedelta(minutes=settings.lockout_minutes)
        await session.flush()
        return None
    credential.failed_attempts = 0
    credential.locked_until = None
    user.last_login_at = now
    await session.flush()
    return user


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def create_session(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    membership_id: uuid.UUID,
    user_id: uuid.UUID,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[UserSession, str]:
    """Create a session and return it with the plaintext refresh token (never stored)."""
    token = secrets.token_urlsafe(48)
    row = UserSession(
        tenant_id=tenant_id,
        membership_id=membership_id,
        user_id=user_id,
        refresh_token_hash=hash_token(token),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=get_settings().session_ttl_hours),
        ip_address=ip_address,
        user_agent=user_agent,
    )
    session.add(row)
    await session.flush()
    return row, token


async def revoke_session(session: AsyncSession, session_id: uuid.UUID) -> None:
    row = await session.get(UserSession, session_id)
    if row is not None and row.revoked_at is None:
        row.revoked_at = datetime.now(timezone.utc)
        await session.flush()


async def resolve_refresh_token(session: AsyncSession, refresh_token: str) -> tuple[UserSession | None, bool]:
    """Return (active session, reuse_detected) for a presented refresh token.

    A token that was already rotated is a reuse signal: the whole login family
    is revoked so a stolen token cannot outlive the legitimate client.
    """
    presented = hash_token(refresh_token)
    row = (
        await session.execute(
            select(UserSession).where(UserSession.refresh_token_hash == presented).with_for_update()
        )
    ).scalar_one_or_none()
    if row is not None:
        if row.revoked_at is not None or row.expires_at <= datetime.now(timezone.utc):
            return None, False
        return row, False

    reused = (
        await session.execute(select(UserSession).where(UserSession.refresh_token_history.contains([presented])))
    ).scalars().first()
    if reused is None:
        return None, False
    logger.warning("Refresh token reuse detected; revoking session family %s", reused.id)
    await revoke_session_family(session, reused)
    return None, True


async def revoke_session_family(session: AsyncSession, user_session: UserSession) -> None:
    """Revoke a login family after refresh-token reuse (one login = one family)."""
    if user_session.revoked_at is None:
        user_session.revoked_at = datetime.now(timezone.utc)
    await session.flush()


async def rotate_refresh_token(session: AsyncSession, user_session: UserSession) -> str:
    """Replace the stored hash, remembering the consumed one, and return the new token."""
    token = secrets.token_urlsafe(48)
    history = list(user_session.refresh_token_history or [])
    history.append(user_session.refresh_token_hash)
    user_session.refresh_token_history = history[-_REFRESH_HISTORY_LIMIT:]
    user_session.refresh_token_hash = hash_token(token)
    await session.flush()
    return token


async def revoke_all_for_membership(session: AsyncSession, membership_id: uuid.UUID) -> int:
    result = await session.execute(
        update(UserSession)
        .where(UserSession.membership_id == membership_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await session.flush()
    return result.rowcount or 0


async def revoke_all_for_user(session: AsyncSession, user_id: uuid.UUID) -> int:
    """Revoke a user's active sessions visible in the current tenant context."""
    result = await session.execute(
        update(UserSession)
        .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await session.flush()
    return result.rowcount or 0


async def revoke_all_for_tenant(session: AsyncSession, tenant_id: uuid.UUID) -> int:
    """Revoke every active session of one tenant (call inside its tenant context)."""
    result = await session.execute(
        update(UserSession)
        .where(UserSession.tenant_id == tenant_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await session.flush()
    return result.rowcount or 0


async def revoke_all_sessions_for_user(user_id: uuid.UUID) -> int:
    """Revoke a user's sessions in every tenant.

    user_session is RLS-protected, so this walks each tenant in its own verified
    context instead of bypassing the policy.
    """
    async with get_session_factory()() as session:
        tenant_ids = list((await session.execute(select(Tenant.id))).scalars().all())
    revoked = 0
    for tenant_id in tenant_ids:
        async with tenant_session(tenant_id) as session:
            revoked += await revoke_all_for_user(session, user_id)
    return revoked


async def change_password(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    current_password: str,
    new_password: str,
) -> None:
    """Verify the current password and store a new hash.

    Callers must revoke sessions afterwards (`revoke_all_sessions_for_user`);
    this function only owns the credential row.
    """
    credential = (
        await session.execute(select(UserCredential).where(UserCredential.user_id == user_id))
    ).scalar_one_or_none()
    if credential is None or not verify_password(current_password, credential.password_hash):
        raise InvalidPassword("Current password is incorrect")
    if verify_password(new_password, credential.password_hash):
        raise ValueError("New password must differ from the current password")
    credential.password_hash = hash_password(new_password)
    credential.password_changed_at = datetime.now(timezone.utc)
    credential.must_change_password = False
    await session.flush()


async def list_user_tenants(user_id: uuid.UUID) -> list[dict]:
    """Every tenant where this user has an active membership.

    Memberships are RLS-protected, so this walks each tenant in its own
    verified context instead of bypassing the policy.
    """
    async with get_session_factory()() as session:
        tenants = (
            await session.execute(select(Tenant.id, Tenant.code, Tenant.name).where(Tenant.status != "cancelled"))
        ).all()
    results = []
    for tenant_id, code, name in tenants:
        async with tenant_session(tenant_id) as session:
            membership_id = (
                await session.execute(
                    select(TenantMembership.id).where(
                        TenantMembership.user_id == user_id,
                        TenantMembership.tenant_id == tenant_id,
                        TenantMembership.status == "active",
                    )
                )
            ).scalar_one_or_none()
        if membership_id is not None:
            results.append(
                {
                    "tenant_id": str(tenant_id),
                    "tenant_code": code,
                    "tenant_name": name,
                    "membership_id": str(membership_id),
                }
            )
    return results
