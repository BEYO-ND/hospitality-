"""Outbox dispatcher (DB-15).

Runs inside a verified tenant context. Publishes due events, backs off on
failure and dead-letters after the retry limit, without ever editing the
original business event.
"""
import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integrations import OutboxDeadLetter, OutboxEvent

Publish = Callable[[OutboxEvent], Awaitable[None]]

DEFAULT_RETRY_LIMIT = 5
DEFAULT_BACKOFF_SECONDS = 60


async def dispatch_due_events(
    session: AsyncSession,
    publish: Publish,
    *,
    limit: int = 100,
    retry_limit: int = DEFAULT_RETRY_LIMIT,
    backoff_seconds: int = DEFAULT_BACKOFF_SECONDS,
    now: datetime | None = None,
) -> dict[str, int]:
    """Publish due pending/failed events; returns counts per outcome.

    The caller owns the transaction and the tenant context.
    """
    now = now or datetime.now(timezone.utc)
    events = list(
        (
            await session.execute(
                select(OutboxEvent)
                .where(
                    OutboxEvent.status.in_(("pending", "failed")),
                    (OutboxEvent.next_attempt_at.is_(None)) | (OutboxEvent.next_attempt_at <= now),
                )
                .order_by(OutboxEvent.created_at)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
        )
        .scalars()
        .all()
    )

    counts = {"published": 0, "failed": 0, "dead_lettered": 0}
    for event in events:
        event.attempts += 1
        try:
            await publish(event)
        except Exception as exc:  # noqa: BLE001 - failures are recorded, not swallowed
            if event.attempts >= retry_limit:
                event.status = "dead_letter"
                event.dead_letter_reason = str(exc)[:2000] or exc.__class__.__name__
                event.next_attempt_at = None
                existing = (
                    await session.execute(
                        select(OutboxDeadLetter).where(
                            OutboxDeadLetter.tenant_id == event.tenant_id,
                            OutboxDeadLetter.event_id == event.event_id,
                        )
                    )
                ).scalars().first()
                if existing is None:
                    session.add(
                        OutboxDeadLetter(
                            tenant_id=event.tenant_id,
                            event_id=event.event_id,
                            reason=event.dead_letter_reason,
                            dead_lettered_at=now,
                        )
                    )
                counts["dead_lettered"] += 1
            else:
                event.status = "failed"
                event.next_attempt_at = now + timedelta(seconds=backoff_seconds * (2 ** (event.attempts - 1)))
                counts["failed"] += 1
        else:
            event.status = "published"
            event.published_at = now
            event.next_attempt_at = None
            counts["published"] += 1
    await session.flush()
    return counts


async def run_for_tenant(
    tenant_id: uuid.UUID,
    publish: Publish,
    **options,
) -> dict[str, int]:
    """Dispatch one tenant's due events in its own verified context."""
    from app.tenant_context import tenant_session

    async with tenant_session(tenant_id) as session:
        return await dispatch_due_events(session, publish, **options)
