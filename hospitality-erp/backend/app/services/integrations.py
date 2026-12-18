"""Outbox inspection and retry services (DB-15)."""
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integrations import OutboxDeadLetter, OutboxEvent


class IntegrationError(Exception):
    """Base class for integration administration failures."""


async def list_outbox(session: AsyncSession, *, status_value: str | None = None, limit: int = 100) -> list[OutboxEvent]:
    query = select(OutboxEvent).order_by(OutboxEvent.created_at.desc()).limit(limit)
    if status_value is not None:
        query = query.where(OutboxEvent.status == status_value)
    return list((await session.execute(query)).scalars().all())


async def list_dead_letters(session: AsyncSession, *, limit: int = 100) -> list[OutboxDeadLetter]:
    return list(
        (await session.execute(select(OutboxDeadLetter).order_by(OutboxDeadLetter.dead_lettered_at.desc()).limit(limit)))
        .scalars()
        .all()
    )


async def retry_event(session: AsyncSession, *, event_id: uuid.UUID) -> OutboxEvent:
    """Return a failed or dead-lettered event to the pending queue.

    The existing dead-letter row is kept as history; if the event fails again the
    original record remains the single dead-letter entry for it.
    """
    event = await session.get(OutboxEvent, event_id)
    if event is None:
        raise LookupError("Outbox event not found")
    if event.status not in ("failed", "dead_letter"):
        raise IntegrationError("Only failed or dead-lettered events can be retried")
    event.status = "pending"
    event.next_attempt_at = None
    event.dead_letter_reason = None
    event.attempts = 0
    await session.flush()
    return event
