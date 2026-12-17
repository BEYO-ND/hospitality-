"""Access administration services (roles, memberships, role assignment)."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.identity import Permission, Role, TenantMembership, TenantMembershipRole


async def create_role(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    code: str,
    name: str,
    description: str | None,
    created_by: uuid.UUID,
) -> Role:
    role = Role(tenant_id=tenant_id, code=code, name=name, description=description, created_by=created_by)
    session.add(role)
    await session.flush()
    return role


async def list_permissions(session: AsyncSession) -> list[Permission]:
    return list((await session.execute(select(Permission).order_by(Permission.code))).scalars().all())


async def list_memberships(session: AsyncSession) -> list[TenantMembership]:
    return list(
        (await session.execute(select(TenantMembership).order_by(TenantMembership.created_at)))
        .scalars()
        .all()
    )


async def assign_membership_roles(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    membership_id: uuid.UUID,
    role_ids: list[uuid.UUID],
    assigned_by: uuid.UUID,
) -> list[TenantMembershipRole]:
    """Make the active role set exactly `role_ids` (adds, reactivates, revokes)."""
    membership = (
        await session.execute(
            select(TenantMembership.id).where(
                TenantMembership.id == membership_id,
                TenantMembership.tenant_id == tenant_id,
            )
        )
    ).first()
    if membership is None:
        raise LookupError("Membership not found in tenant")

    wanted = set(role_ids)
    if wanted:
        valid = set(
            (
                await session.execute(select(Role.id).where(Role.tenant_id == tenant_id, Role.id.in_(wanted)))
            ).scalars().all()
        )
        if valid != wanted:
            raise ValueError("Unknown role for tenant")

    now = datetime.now(timezone.utc)
    existing = list(
        (
            await session.execute(
                select(TenantMembershipRole).where(TenantMembershipRole.membership_id == membership_id)
            )
        )
        .scalars()
        .all()
    )
    by_role = {row.role_id: row for row in existing}
    for role_id in wanted:
        row = by_role.get(role_id)
        if row is None:
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=membership_id,
                    role_id=role_id,
                    assigned_by=assigned_by,
                    assigned_at=now,
                )
            )
        elif row.status != "active":
            row.status = "active"
            row.revoked_at = None
            row.assigned_at = now
            row.assigned_by = assigned_by
    for role_id, row in by_role.items():
        if role_id not in wanted and row.status == "active":
            row.status = "inactive"
            row.revoked_at = now
    await session.flush()
    return list(
        (
            await session.execute(
                select(TenantMembershipRole).where(TenantMembershipRole.membership_id == membership_id)
            )
        )
        .scalars()
        .all()
    )
