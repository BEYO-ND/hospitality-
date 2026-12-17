"""Tests for the outbox dispatcher.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.models.identity import User
from app.models.integrations import OutboxDeadLetter, OutboxEvent
from app.models.tenancy import Tenant
from app.tenant_context import tenant_session
from app.workers.outbox_dispatcher import dispatch_due_events


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    tenant_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"disp-{suffix}", name="Dispatcher", region_code="eu-west", currency_code="EUR"))
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            ok_event = OutboxEvent(
                tenant_id=tenant_id,
                event_type="reservation.confirmed",
                occurred_at=datetime.now(timezone.utc),
                aggregate_type="reservation",
                aggregate_id=uuid.uuid4(),
            )
            bad_event = OutboxEvent(
                tenant_id=tenant_id,
                event_type="restaurant.order.completed",
                occurred_at=datetime.now(timezone.utc),
                aggregate_type="sales_order",
                aggregate_id=uuid.uuid4(),
            )
            session.add_all([ok_event, bad_event])
            await session.flush()
            ok_id, bad_id = ok_event.event_id, bad_event.event_id

        published = []

        async def publish(event: OutboxEvent) -> None:
            if event.event_id == bad_id:
                raise RuntimeError("consumer unavailable")
            published.append(event.event_id)

        async with tenant_session(tenant_id) as session:
            counts = await dispatch_due_events(session, publish, retry_limit=2, backoff_seconds=60)
        assert counts == {"published": 1, "failed": 1, "dead_lettered": 0}
        assert published == [ok_id]

        async with tenant_session(tenant_id) as session:
            row = await session.get(OutboxEvent, bad_id)
            assert row.status == "failed"
            assert row.attempts == 1
            assert row.next_attempt_at is not None

        # Not due yet: no retry.
        async with tenant_session(tenant_id) as session:
            counts = await dispatch_due_events(session, publish, retry_limit=2, backoff_seconds=60)
        assert counts == {"published": 0, "failed": 0, "dead_lettered": 0}

        # After the backoff: second failure reaches the retry limit and dead-letters.
        async with tenant_session(tenant_id) as session:
            counts = await dispatch_due_events(
                session,
                publish,
                retry_limit=2,
                backoff_seconds=60,
                now=datetime.now(timezone.utc) + timedelta(minutes=5),
            )
        assert counts == {"published": 0, "failed": 0, "dead_lettered": 1}

        async with tenant_session(tenant_id) as session:
            row = await session.get(OutboxEvent, bad_id)
            assert row.status == "dead_letter"
            assert row.dead_letter_reason == "consumer unavailable"
            dead_letters = (await session.execute(text("SELECT count(*) FROM integrations.outbox_dead_letter"))).scalar_one()
            assert dead_letters == 1
    finally:
        async with tenant_session(tenant_id) as session:
            await session.execute(delete(OutboxDeadLetter).where(OutboxDeadLetter.tenant_id == tenant_id))
            await session.execute(delete(OutboxEvent).where(OutboxEvent.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_outbox_dispatcher() -> None:
    asyncio.run(_run())
