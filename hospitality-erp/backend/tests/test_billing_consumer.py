"""Tests for the SaaS usage consumer and aggregation.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.models.billing import BillingPeriod, UsageRate, UsageRecord, UsageSummary
from app.models.identity import User
from app.models.integrations import OutboxEvent
from app.models.platform import UsageMetric
from app.models.tenancy import Tenant
from app.services.billing import aggregate_usage, capture_usage
from app.tenant_context import tenant_session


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
    user_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"cons-{suffix}", name="Consumer", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"cons-{suffix}@example.com", display_name="Consumer User"))
        metric_id = (
            await session.execute(text("SELECT id FROM platform.usage_metric WHERE event_type = 'reservation.confirmed'"))
        ).scalar_one_or_none()
        created_metric = metric_id is None
        if created_metric:
            metric = UsageMetric(code=f"reservation-{suffix}", name="Reservation", event_type="reservation.confirmed", unit="event")
            session.add(metric)
            await session.flush()
            metric_id = metric.id
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            period = BillingPeriod(tenant_id=tenant_id, year=2026, month=12, created_by=user_id)
            session.add(period)
            await session.flush()
            session.add(
                UsageRate(
                    tenant_id=tenant_id,
                    metric_id=metric_id,
                    unit_price_amount=Decimal("2.5000"),
                    effective_from=datetime(2026, 1, 1).date(),
                    created_by=user_id,
                )
            )
            event = OutboxEvent(
                tenant_id=tenant_id,
                event_type="reservation.confirmed",
                occurred_at=datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc),
                aggregate_type="reservation",
                aggregate_id=uuid.uuid4(),
            )
            other_event = OutboxEvent(
                tenant_id=tenant_id,
                event_type="room.status.changed",
                occurred_at=datetime(2026, 12, 17, 11, 0, tzinfo=timezone.utc),
                aggregate_type="room_status",
                aggregate_id=uuid.uuid4(),
            )
            session.add_all([event, other_event])
            await session.flush()
            period_id = period.id

        async with tenant_session(tenant_id) as session:
            event = await session.get(OutboxEvent, event.event_id)
            record = await capture_usage(session, event=event)
            assert record is not None
            record_id = record.id
            again = await capture_usage(session, event=event)
            assert again.id == record_id
            other = await session.get(OutboxEvent, other_event.event_id)
            assert await capture_usage(session, event=other) is None

        async with tenant_session(tenant_id) as session:
            count = (await session.execute(text("SELECT count(*) FROM billing.usage_record"))).scalar_one()
            assert count == 1

        async with tenant_session(tenant_id) as session:
            summaries = await aggregate_usage(session, billing_period_id=period_id)
            assert len(summaries) == 1
            assert summaries[0].event_count == 1
            assert summaries[0].quantity == Decimal("1.0000")
            assert summaries[0].amount == Decimal("2.5000")
            assert summaries[0].rate_snapshot == Decimal("2.5000")

        async with tenant_session(tenant_id) as session:
            summaries = await aggregate_usage(session, billing_period_id=period_id)
            assert len(summaries) == 0  # no captured records remain
            total = (await session.execute(text("SELECT count(*) FROM billing.usage_summary"))).scalar_one()
            assert total == 1
            status = (await session.execute(text("SELECT status FROM billing.usage_record"))).scalar_one()
            assert status == "aggregated"
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (UsageSummary, UsageRecord, UsageRate, BillingPeriod):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(OutboxEvent).where(OutboxEvent.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            if created_metric:
                await session.execute(delete(UsageMetric).where(UsageMetric.id == metric_id))
            await session.execute(delete(User).where(User.id == user_id))
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_billing_usage_consumer() -> None:
    asyncio.run(_run())
