"""Transactional outbox helper (DB-15)."""
import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integrations import OutboxEvent


async def emit_event(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    event_type: str,
    aggregate_type: str,
    aggregate_id: uuid.UUID,
    property_id: uuid.UUID | None = None,
    payload: dict | None = None,
    correlation_id: uuid.UUID | None = None,
    event_version: int = 1,
) -> OutboxEvent:
    """Append a domain event in the caller's transaction."""
    event = OutboxEvent(
        tenant_id=tenant_id,
        event_type=event_type,
        event_version=event_version,
        property_id=property_id,
        occurred_at=datetime.now(timezone.utc),
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        correlation_id=correlation_id,
        payload=payload or {},
    )
    session.add(event)
    await session.flush()
    return event
