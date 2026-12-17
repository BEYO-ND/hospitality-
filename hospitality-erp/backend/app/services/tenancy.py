"""Platform-level tenancy services.

These operations act on the tenant root and therefore run without tenant RLS
context. They are intended for platform provisioning (and later the platform
admin API), never for tenant-scoped requests.
"""
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tenancy import Tenant


class DuplicateTenantCode(Exception):
    """Raised when the tenant code already exists."""


async def create_tenant(
    session: AsyncSession,
    *,
    code: str,
    name: str,
    region_code: str,
    currency_code: str,
    timezone: str = "UTC",
    status: str = "trial",
    created_by: uuid.UUID | None = None,
) -> Tenant:
    tenant = Tenant(
        code=code,
        name=name,
        region_code=region_code,
        currency_code=currency_code,
        timezone=timezone,
        status=status,
        created_by=created_by,
    )
    session.add(tenant)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise DuplicateTenantCode(code) from exc
    return tenant


async def get_tenant(session: AsyncSession, tenant_id: uuid.UUID) -> Tenant | None:
    return await session.get(Tenant, tenant_id)


async def list_tenants(session: AsyncSession) -> list[Tenant]:
    result = await session.execute(select(Tenant).order_by(Tenant.code))
    return list(result.scalars().all())


async def update_tenant(session: AsyncSession, tenant_id: uuid.UUID, **fields) -> Tenant:
    tenant = await session.get(Tenant, tenant_id)
    if tenant is None:
        raise LookupError(f"tenant {tenant_id} not found")
    for name, value in fields.items():
        if not hasattr(tenant, name):
            raise AttributeError(f"tenant has no field {name!r}")
        setattr(tenant, name, value)
    await session.flush()
    return tenant
