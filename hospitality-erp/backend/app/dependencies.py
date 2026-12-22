"""Request dependencies for tenant context and authorization.

The tenant and membership ids come from a verified source: the short-lived
access token (R-11) or, until full authentication wiring exists, the
`request.state` values set by the authentication layer. Only
`environment == 'local'` may fall back to the `X-Tenant-Id` and
`X-Membership-Id` headers; that fallback never applies in staging or production.
"""
import logging
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.identity import TenantMembership
from app.services.audit import record_audit
from app.services.authorization import effective_permissions
from app.services.tokens import InvalidToken, decode_access_token
from app.settings import get_settings
from app.tenant_context import tenant_session

logger = logging.getLogger(__name__)


async def get_bearer_claims(request: Request) -> dict | None:
    header = request.headers.get("Authorization")
    if not header:
        return None
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Authorization header")
    try:
        return decode_access_token(token)
    except InvalidToken:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired access token")


def _claim_uuid(claims: dict, name: str) -> uuid.UUID:
    """Read a UUID claim, failing closed (401) when it is missing or malformed."""
    try:
        return uuid.UUID(str(claims[name]))
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired access token")


async def get_tenant_id(
    request: Request,
    x_tenant_id: Annotated[str | None, Header()] = None,
    claims: Annotated[dict | None, Depends(get_bearer_claims)] = None,
) -> uuid.UUID:
    if claims is not None:
        # No fallback: a token without a tenant claim is rejected, never defaulted.
        return _claim_uuid(claims, "tid")
    tenant_id = getattr(request.state, "tenant_id", None)
    if tenant_id is None and get_settings().environment == "local" and x_tenant_id:
        try:
            tenant_id = uuid.UUID(x_tenant_id)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid X-Tenant-Id")
    if tenant_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Tenant context required")
    return tenant_id


async def get_tenant_session(
    tenant_id: Annotated[uuid.UUID, Depends(get_tenant_id)],
) -> AsyncIterator[AsyncSession]:
    async with tenant_session(tenant_id) as session:
        yield session


@dataclass(frozen=True)
class TenantPrincipal:
    tenant_id: uuid.UUID
    membership_id: uuid.UUID
    user_id: uuid.UUID
    session_id: uuid.UUID | None = None


async def get_principal(
    request: Request,
    tenant_id: Annotated[uuid.UUID, Depends(get_tenant_id)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    claims: Annotated[dict | None, Depends(get_bearer_claims)] = None,
) -> TenantPrincipal:
    if claims is not None:
        membership_id = _claim_uuid(claims, "mid")
        session_id = _claim_uuid(claims, "sid")
        active = (
            await session.execute(
                text("SELECT 1 FROM identity.user_session WHERE id = :sid AND revoked_at IS NULL AND expires_at > now()"),
                {"sid": session_id},
            )
        ).first()
        if active is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session revoked or expired")
    else:
        session_id = None
        membership_id = getattr(request.state, "membership_id", None)
        if membership_id is None and get_settings().environment == "local":
            header = request.headers.get("X-Membership-Id")
            if header:
                try:
                    membership_id = uuid.UUID(header)
                except ValueError:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid X-Membership-Id")
        if membership_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Membership context required")
    row = (
        await session.execute(
            text("SELECT user_id FROM identity.tenant_membership WHERE id = :id AND tenant_id = :tenant_id AND status = 'active'"),
            {"id": membership_id, "tenant_id": tenant_id},
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive membership")
    if claims is not None and str(row[0]) != claims["sub"]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token does not match membership user")
    return TenantPrincipal(tenant_id=tenant_id, membership_id=membership_id, user_id=row[0], session_id=session_id)


async def get_department_scope(
    principal: Annotated[TenantPrincipal, Depends(get_principal)],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> uuid.UUID | None:
    """Department the caller is limited to, or None for tenant-wide access.

    A membership without a department administers the whole tenant; one with a
    department (a manager) only manages members of that department.
    """
    membership = await session.get(TenantMembership, principal.membership_id)
    return membership.department_id if membership is not None else None


def require_permission(code: str):
    """Dependency factory enforcing one permission code (deny by default)."""

    async def dependency(
        principal: Annotated[TenantPrincipal, Depends(get_principal)],
        session: Annotated[AsyncSession, Depends(get_tenant_session)],
    ) -> TenantPrincipal:
        if code not in await effective_permissions(session, principal.membership_id):
            # The request transaction rolls back on the 403, so the denial is
            # audited in its own short transaction. A failed audit never hides
            # the denial itself.
            try:
                async with tenant_session(principal.tenant_id) as audit_session:
                    await record_audit(
                        audit_session,
                        tenant_id=principal.tenant_id,
                        action_code="access.denied",
                        actor_id=principal.user_id,
                        resource_type="permission",
                        result="failure",
                        details={"permission": code},
                    )
            except Exception as exc:  # noqa: BLE001 - best-effort audit
                logger.warning("Could not record permission denial (%s)", type(exc).__name__)
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Missing permission: {code}")
        return principal

    # Lets the route-authorization audit find the guard on every route.
    dependency.permission_code = code
    return dependency
