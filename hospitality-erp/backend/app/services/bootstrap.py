"""First-run bootstrap of the platform administrator from settings.

Used by both ``python -m app.cli create-platform-admin`` and the API startup,
so the CLI and the service follow exactly the same rules.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session_factory
from app.models.identity import TenantMembership, User, UserCredential
from app.models.platform import PlatformAdmin
from app.models.identity import Role, RolePermission
from app.models.tenancy import Tenant
from app.security.passwords import hash_password
from app.services import platform_admin as platform_admin_service
from app.permissions import ensure_api_permissions
from app.tenant_context import tenant_session
from app.settings import get_settings

logger = logging.getLogger(__name__)


async def reconcile_permission_catalog() -> None:
    """Ensure canonical permissions exist and full-access tenant roles receive them."""
    async with get_session_factory()() as session:
        tenant_rows = (await session.execute(select(Tenant.id))).scalars().all()

    for tenant_id in tenant_rows:
        async with tenant_session(tenant_id) as session:
            permission_ids = await ensure_api_permissions(session)
            roles = (
                await session.execute(
                    select(Role).where(
                        Role.tenant_id == tenant_id,
                        Role.code.in_(["owner", "administrator"]),
                    )
                )
            ).scalars().all()
            for role in roles:
                granted = set(
                    (
                        await session.execute(
                            select(RolePermission.permission_id).where(
                                RolePermission.tenant_id == tenant_id,
                                RolePermission.role_id == role.id,
                            )
                        )
                    ).scalars().all()
                )
                for permission_id in permission_ids:
                    if permission_id not in granted:
                        session.add(
                            RolePermission(
                                tenant_id=tenant_id,
                                role_id=role.id,
                                permission_id=permission_id,
                                created_by=role.created_by,
                            )
                        )
            await session.commit()


EXAMPLE_EMAIL = "admin@example.com"
EXAMPLE_PASSWORD = "change-me"
_TENANT_REGION = "eu-west"
_TENANT_CURRENCY = "EUR"

_last_result: dict | None = None
_last_error: str | None = None


def bootstrap_status() -> dict:
    """Safe summary for /health/ready: never includes credentials."""
    settings = get_settings()
    return {
        "configured": bool(settings.platform_admin_email and settings.platform_admin_password),
        "last_result": _last_result,
        "last_error": _last_error,
    }


async def ensure_platform_admin(
    session: AsyncSession,
    *,
    email: str,
    password: str | None = None,
    display_name: str | None = None,
    tenant_code: str | None = None,
) -> dict:
    """Create the user, tenant/membership and platform admin when missing.

    Idempotent and non-destructive: an existing user keeps its password, an
    existing tenant is reused, and an existing platform admin keeps its status.
    """
    email = email.strip().lower()
    now = datetime.now(timezone.utc)

    user = (await session.execute(select(User).where(User.email == email))).scalars().first()
    created_user = False
    if user is None:
        if not password:
            raise ValueError(f"User {email!r} does not exist; a password is required to create it")
        user = User(email=email, display_name=display_name or email.split("@")[0])
        session.add(user)
        await session.flush()
        session.add(
            UserCredential(
                user_id=user.id,
                password_hash=hash_password(password),
                password_changed_at=now,
            )
        )
        created_user = True

    membership_id = None
    created_tenant = False
    if tenant_code:
        tenant = (await session.execute(select(Tenant).where(Tenant.code == tenant_code))).scalars().first()
        if tenant is None:
            tenant = Tenant(
                code=tenant_code,
                name=tenant_code.replace("-", " ").title(),
                region_code=_TENANT_REGION,
                currency_code=_TENANT_CURRENCY,
            )
            session.add(tenant)
            await session.flush()
            created_tenant = True
        # Tenant-owned tables are RLS-forced; the setting applies to this transaction.
        await session.execute(text("SELECT set_config('app.tenant_id', :tid, true)"), {"tid": str(tenant.id)})
        membership = (
            await session.execute(
                select(TenantMembership).where(
                    TenantMembership.tenant_id == tenant.id, TenantMembership.user_id == user.id
                )
            )
        ).scalars().first()
        if membership is None:
            membership = TenantMembership(
                tenant_id=tenant.id, user_id=user.id, status="active", joined_at=now, created_by=user.id
            )
            session.add(membership)
            await session.flush()
        elif membership.status != "active":
            membership.status = "active"
        membership_id = membership.id

    existing = (await session.execute(select(PlatformAdmin).where(PlatformAdmin.user_id == user.id))).scalars().first()
    if existing is not None:
        return {
            "user_id": str(user.id),
            "email": email,
            "platform_admin_id": str(existing.id),
            "status": existing.status,
            "tenant_code": tenant_code,
            "membership_id": str(membership_id) if membership_id else None,
            "created_user": created_user,
            "created_tenant": created_tenant,
            "created_admin": False,
        }

    # The audit insert policy checks app.user_id against active platform admins.
    # The row below is inserted in this transaction, so it is visible to the check.
    await session.execute(text("SELECT set_config('app.user_id', :uid, true)"), {"uid": str(user.id)})
    row = await platform_admin_service.create_admin(session, user_id=user.id, created_by=user.id)
    return {
        "user_id": str(user.id),
        "email": email,
        "platform_admin_id": str(row.id),
        "status": row.status,
        "tenant_code": tenant_code,
        "membership_id": str(membership_id) if membership_id else None,
        "created_user": created_user,
        "created_tenant": created_tenant,
        "created_admin": True,
    }


async def bootstrap_from_settings() -> dict | None:
    """Ensure the platform admin configured in .env exists (first run only).

    Returns None when bootstrap is not configured, when an administrator
    already exists, or when it fails. Failures are logged and reported through
    `bootstrap_status()` instead of preventing the API from starting.
    """
    global _last_result, _last_error
    _last_result, _last_error = None, None

    settings = get_settings()
    email = (settings.platform_admin_email or "").strip().lower()
    password = settings.platform_admin_password
    if not email or not password:
        return None
    if settings.environment != "local" and (email == EXAMPLE_EMAIL or password == EXAMPLE_PASSWORD):
        _last_error = "example credentials refused outside local"
        logger.error("Refusing example platform-admin credentials outside local; set real values in .env")
        return None

    try:
        async with get_session_factory()() as session:
            if (await session.execute(select(PlatformAdmin))).scalars().first() is not None:
                return None
            try:
                result = await ensure_platform_admin(
                    session,
                    email=email,
                    password=password,
                    display_name=settings.platform_admin_display_name,
                    tenant_code=settings.platform_admin_tenant_code,
                )
                await session.commit()
            except IntegrityError:
                # Two instances started together: the other one won the race.
                await session.rollback()
                logger.info("Platform admin bootstrap lost a race to another instance; nothing to do")
                return None
    except Exception as exc:  # noqa: BLE001 - startup must not die on a bootstrap failure
        _last_error = type(exc).__name__
        logger.exception("Platform admin bootstrap failed; the API keeps running")
        return None

    _last_result = {
        "email": email,
        "tenant_code": settings.platform_admin_tenant_code,
        "created_admin": result["created_admin"],
        "created_tenant": result["created_tenant"],
    }
    logger.info(
        "Platform admin ensured for %s (tenant %s, created_admin=%s, created_tenant=%s)",
        email,
        settings.platform_admin_tenant_code,
        result["created_admin"],
        result["created_tenant"],
    )
    return result
