"""Tenant invitation services (DB-03).

Invitations are tenant-owned and RLS-protected. Invite and accept both run
inside a tenant context. The token is stored only as a SHA-256 hash.
"""
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.identity import TenantInvitation, TenantMembership, TenantMembershipRole, User
from app.services.auth import hash_token


class InvitationError(Exception):
    """Base class for invitation failures."""


class InvitationNotFound(InvitationError):
    pass


class InvitationExpired(InvitationError):
    pass


class InvitationEmailMismatch(InvitationError):
    pass


async def create_invitation(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    email: str,
    initial_role_id: uuid.UUID | None,
    created_by: uuid.UUID,
    ttl_days: int = 7,
) -> tuple[TenantInvitation, str]:
    """Create a pending invitation and return it with the plaintext token."""
    now = datetime.now(timezone.utc)
    token = secrets.token_urlsafe(32)
    row = TenantInvitation(
        tenant_id=tenant_id,
        email=email.strip().lower(),
        initial_role_id=initial_role_id,
        status="pending",
        token_hash=hash_token(token),
        expires_at=now + timedelta(days=ttl_days),
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row, token


async def accept_invitation(session: AsyncSession, *, token: str, user_id: uuid.UUID) -> TenantMembership:
    """Accept an invitation for an existing global user with the matching email."""
    invitation = (
        await session.execute(select(TenantInvitation).where(TenantInvitation.token_hash == hash_token(token)))
    ).scalar_one_or_none()
    if invitation is None or invitation.status != "pending":
        raise InvitationNotFound("Invitation not found or not pending")
    now = datetime.now(timezone.utc)
    if invitation.expires_at <= now:
        invitation.status = "expired"
        await session.flush()
        raise InvitationExpired("Invitation expired")
    user = await session.get(User, user_id)
    if user is None or user.email.strip().lower() != invitation.email:
        raise InvitationEmailMismatch("Invitation email does not match user")

    membership = (
        await session.execute(
            select(TenantMembership).where(
                TenantMembership.tenant_id == invitation.tenant_id,
                TenantMembership.user_id == user_id,
            )
        )
    ).scalar_one_or_none()
    if membership is None:
        membership = TenantMembership(
            tenant_id=invitation.tenant_id,
            user_id=user_id,
            status="active",
            joined_at=now,
            invited_by=invitation.created_by,
            created_by=invitation.created_by,
        )
        session.add(membership)
        await session.flush()
    elif membership.status != "active":
        membership.status = "active"
        membership.joined_at = membership.joined_at or now

    if invitation.initial_role_id is not None:
        existing = (
            await session.execute(
                select(TenantMembershipRole.id).where(
                    TenantMembershipRole.tenant_id == invitation.tenant_id,
                    TenantMembershipRole.membership_id == membership.id,
                    TenantMembershipRole.role_id == invitation.initial_role_id,
                )
            )
        ).first()
        if existing is None:
            session.add(
                TenantMembershipRole(
                    tenant_id=invitation.tenant_id,
                    membership_id=membership.id,
                    role_id=invitation.initial_role_id,
                    assigned_by=invitation.created_by,
                    assigned_at=now,
                )
            )

    invitation.status = "accepted"
    invitation.accepted_at = now
    await session.flush()
    return membership
