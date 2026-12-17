"""Platform administration services (DB-01/DB-15).

Platform administration is separate from tenant roles. Every operation writes an
audit row in the same transaction (E14).
"""
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.platform import PlatformAdmin
from app.models.tenancy import Tenant
from app.services.audit import record_audit


class PlatformAdminError(Exception):
    """Base class for platform administration failures."""


async def is_platform_admin(session: AsyncSession, user_id: uuid.UUID) -> bool:
    return (
        await session.execute(
            select(PlatformAdmin.id).where(PlatformAdmin.user_id == user_id, PlatformAdmin.status == "active")
        )
    ).first() is not None


async def create_admin(session: AsyncSession, *, user_id: uuid.UUID, created_by: uuid.UUID) -> PlatformAdmin:
    row = PlatformAdmin(user_id=user_id, created_by=created_by)
    session.add(row)
    await session.flush()
    await record_audit(
        session, tenant_id=None, action_code="platform.admin.granted", actor_id=created_by, resource_type="platform_admin", resource_id=row.id
    )
    return row


async def set_admin_status(session: AsyncSession, *, user_id: uuid.UUID, status_value: str, actor_id: uuid.UUID) -> PlatformAdmin:
    row = (
        await session.execute(select(PlatformAdmin).where(PlatformAdmin.user_id == user_id))
    ).scalars().first()
    if row is None:
        raise LookupError("Platform admin not found")
    if status_value not in ("active", "suspended"):
        raise PlatformAdminError("Status must be active or suspended")
    row.status = status_value
    await session.flush()
    await record_audit(
        session, tenant_id=None, action_code=f"platform.admin.{status_value}", actor_id=actor_id, resource_type="platform_admin", resource_id=row.id
    )
    return row


async def list_admins(session: AsyncSession) -> list[PlatformAdmin]:
    return list((await session.execute(select(PlatformAdmin).order_by(PlatformAdmin.created_at))).scalars().all())


async def create_tenant(
    session: AsyncSession,
    *,
    code: str,
    name: str,
    region_code: str,
    currency_code: str,
    timezone_name: str,
    actor_id: uuid.UUID,
) -> Tenant:
    row = Tenant(
        code=code, name=name, region_code=region_code, currency_code=currency_code, timezone=timezone_name, created_by=actor_id
    )
    session.add(row)
    await session.flush()
    await record_audit(
        session, tenant_id=None, action_code="platform.tenant.created", actor_id=actor_id, resource_type="tenant", resource_id=row.id
    )
    return row


async def list_tenants(session: AsyncSession) -> list[Tenant]:
    return list((await session.execute(select(Tenant).order_by(Tenant.code))).scalars().all())


async def update_tenant(session: AsyncSession, *, tenant_id: uuid.UUID, actor_id: uuid.UUID, **fields) -> Tenant:
    row = await session.get(Tenant, tenant_id)
    if row is None:
        raise LookupError("Tenant not found")
    allowed = {"name", "region_code", "timezone", "status"}
    for key, value in fields.items():
        if key not in allowed:
            raise PlatformAdminError(f"Field {key} cannot be updated here")
        if key == "status" and value not in ("trial", "active", "suspended", "cancelled"):
            raise PlatformAdminError("Invalid tenant status")
        setattr(row, key, value)
    await session.flush()
    await record_audit(
        session, tenant_id=None, action_code="platform.tenant.updated", actor_id=actor_id, resource_type="tenant", resource_id=row.id
    )
    return row
