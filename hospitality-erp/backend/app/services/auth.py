"""Authentication and session services (R-11).

Password hashing is pluggable (`app.security.passwords`): the stored value names
its scheme, so a new hasher never breaks old hashes. Refresh tokens are random
and stored only as SHA-256 hashes.
"""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.identity import User, UserCredential, UserSession
from app.security.passwords import hash_password, verify_password

__all__ = ["hash_password", "verify_password", "authenticate", "create_session", "revoke_session", "find_session_by_refresh_token", "rotate_refresh_token", "revoke_all_for_membership", "hash_token"]
from app.settings import get_settings


async def authenticate(session: AsyncSession, *, email: str, password: str) -> User | None:
    """Verify credentials. Resets counters on success, increments and locks on failure."""
    settings = get_settings()
    user = (
        await session.execute(select(User).where(func.lower(User.email) == email.strip().lower()))
    ).scalar_one_or_none()
    if user is None or user.status != "active":
        return None
    credential = (
        await session.execute(select(UserCredential).where(UserCredential.user_id == user.id))
    ).scalar_one_or_none()
    if credential is None:
        return None
    now = datetime.now(timezone.utc)
    if credential.locked_until is not None and credential.locked_until > now:
        return None
    if not verify_password(password, credential.password_hash):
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


async def find_session_by_refresh_token(session: AsyncSession, refresh_token: str) -> UserSession | None:
    """Return an active, unexpired session for a refresh token, or None."""
    row = (
        await session.execute(select(UserSession).where(UserSession.refresh_token_hash == hash_token(refresh_token)))
    ).scalar_one_or_none()
    if row is None or row.revoked_at is not None or row.expires_at <= datetime.now(timezone.utc):
        return None
    return row


async def rotate_refresh_token(session: AsyncSession, user_session: UserSession) -> str:
    """Replace the stored hash and return the new plaintext refresh token."""
    token = secrets.token_urlsafe(48)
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
