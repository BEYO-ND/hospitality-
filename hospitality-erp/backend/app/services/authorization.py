"""Authorization services (DB-03: deny by default, additive grants)."""
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def effective_permissions(session: AsyncSession, membership_id: uuid.UUID) -> set[str]:
    """Return the union of permission codes granted by active tenant-wide roles.

    Must run inside a tenant context so RLS restricts rows to the tenant.
    """
    result = await session.execute(
        text(
            """
            SELECT DISTINCT p.code
            FROM identity.tenant_membership_role mr
            JOIN identity.role_permission rp
              ON rp.tenant_id = mr.tenant_id AND rp.role_id = mr.role_id
            JOIN identity.permission p ON p.id = rp.permission_id
            WHERE mr.membership_id = :membership_id
              AND mr.status = 'active'
            """
        ),
        {"membership_id": membership_id},
    )
    return set(result.scalars().all())


async def has_permission(session: AsyncSession, membership_id: uuid.UUID, code: str) -> bool:
    return code in await effective_permissions(session, membership_id)
