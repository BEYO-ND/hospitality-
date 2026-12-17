"""Audit write path (DB-15).

The audit log is append-only: rows are inserted here and can never be updated
or deleted (enforced by a database trigger).
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import PlatformAuditLog


async def record_audit(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID | None,
    action_code: str,
    actor_id: uuid.UUID | None = None,
    resource_type: str | None = None,
    resource_id: uuid.UUID | None = None,
    result: str = "success",
    details: dict | None = None,
) -> PlatformAuditLog:
    row = PlatformAuditLog(
        tenant_id=tenant_id,
        action_code=action_code,
        resource_type=resource_type,
        resource_id=resource_id,
        actor_id=actor_id,
        performed_at=datetime.now(timezone.utc),
        result=result,
        details=details,
    )
    session.add(row)
    await session.flush()
    return row


async def list_audit(session: AsyncSession, *, limit: int = 100) -> list[PlatformAuditLog]:
    return list(
        (
            await session.execute(
                select(PlatformAuditLog).order_by(PlatformAuditLog.performed_at.desc()).limit(limit)
            )
        )
        .scalars()
        .all()
    )
