"""Outbox inspection and retry services (DB-15)."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integrations import OutboxDeadLetter, OutboxEvent


class IntegrationError(Exception):
    """Base class for integration administration failures."""


async def list_outbox(
    session: AsyncSession, *, status_value: str | None = None, limit: int = 100, offset: int = 0
) -> list[OutboxEvent]:
    query = (
        select(OutboxEvent)
        .order_by(OutboxEvent.created_at.desc(), OutboxEvent.event_id.desc())
        .limit(limit)
        .offset(offset)
    )
    if status_value is not None:
        query = query.where(OutboxEvent.status == status_value)
    return list((await session.execute(query)).scalars().all())


async def list_dead_letters(session: AsyncSession, *, limit: int = 100, offset: int = 0) -> list[OutboxDeadLetter]:
    return list(
        (
            await session.execute(
                select(OutboxDeadLetter)
                .order_by(OutboxDeadLetter.dead_lettered_at.desc(), OutboxDeadLetter.id.desc())
                .limit(limit)
                .offset(offset)
            )
        )
        .scalars()
        .all()
    )


async def outbox_summary(session: AsyncSession) -> dict:
    """Backlog and dead-letter counts for one tenant, for monitoring."""
    counts = dict(
        (await session.execute(select(OutboxEvent.status, func.count()).group_by(OutboxEvent.status))).all()
    )
    oldest = (
        await session.execute(
            select(func.min(OutboxEvent.created_at)).where(OutboxEvent.status.in_(("pending", "failed")))
        )
    ).scalar_one_or_none()
    return {
        "pending": counts.get("pending", 0),
        "failed": counts.get("failed", 0),
        "dead_letter": counts.get("dead_letter", 0),
        "published": counts.get("published", 0),
        "backlog": counts.get("pending", 0) + counts.get("failed", 0),
        "oldest_backlog_at": oldest.isoformat() if oldest else None,
    }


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


async def retry_dead_letter(session: AsyncSession, *, dead_letter_id: uuid.UUID) -> OutboxEvent:
    """Retry the event behind one dead-letter record (the record itself stays as history)."""
    row = await session.get(OutboxDeadLetter, dead_letter_id)
    if row is None:
        raise LookupError("Dead letter not found")
    return await retry_event(session, event_id=row.event_id)


async def undo_retry(session: AsyncSession, *, event_id: uuid.UUID) -> OutboxEvent:
    """Return a just-retried event to its failed/dead-letter state.

    Only possible while the dispatcher has not picked it up: the row is locked
    so a concurrent dispatch either finishes first (then this is a 409) or sees
    the restored state.
    """
    event = (
        await session.execute(select(OutboxEvent).where(OutboxEvent.event_id == event_id).with_for_update())
    ).scalars().first()
    if event is None:
        raise LookupError("Outbox event not found")
    if event.status != "pending" or event.attempts != 0:
        raise IntegrationError("Retry can no longer be undone: the event was already processed")
    dead = (
        await session.execute(
            select(OutboxDeadLetter).where(
                OutboxDeadLetter.tenant_id == event.tenant_id, OutboxDeadLetter.event_id == event.event_id
            )
        )
    ).scalars().first()
    if dead is not None:
        event.status = "dead_letter"
        event.dead_letter_reason = dead.reason
        event.next_attempt_at = None
    else:
        event.status = "failed"
        event.next_attempt_at = datetime.now(timezone.utc)
    await session.flush()
    return event
