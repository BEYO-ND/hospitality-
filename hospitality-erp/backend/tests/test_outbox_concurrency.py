"""Concurrency test: two dispatchers never publish the same event twice.

Uses FOR UPDATE SKIP LOCKED in separate tenant transactions.
Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.models.integrations import OutboxEvent
from app.models.tenancy import Tenant
from app.tenant_context import tenant_session
from app.workers.outbox_dispatcher import run_for_tenant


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
        session.add(Tenant(id=tenant_id, code=f"obc-{suffix}", name="Outbox Concurrency", region_code="eu-west", currency_code="EUR"))
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            for index in range(4):
                session.add(
                    OutboxEvent(
                        tenant_id=tenant_id,
                        event_type=f"test.event.{index}",
                        occurred_at=datetime.now(timezone.utc),
                        aggregate_type="test",
                        aggregate_id=uuid.uuid4(),
                    )
                )

        published: list[uuid.UUID] = []

        async def publish(event: OutboxEvent) -> None:
            published.append(event.event_id)
            await asyncio.sleep(0.05)

        results = await asyncio.gather(
            run_for_tenant(tenant_id, publish, backoff_seconds=60),
            run_for_tenant(tenant_id, publish, backoff_seconds=60),
        )
        assert len(published) == 4
        assert len(set(published)) == 4
        assert sum(result["published"] for result in results) == 4

        async with tenant_session(tenant_id) as session:
            statuses = (await session.execute(text("SELECT status FROM integrations.outbox_event"))).scalars().all()
            assert statuses == ["published"] * 4
    finally:
        async with tenant_session(tenant_id) as session:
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


def test_concurrent_dispatchers() -> None:
    asyncio.run(_run())
