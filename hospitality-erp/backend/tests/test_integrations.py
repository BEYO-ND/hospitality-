"""Integration test: outbox, webhooks and SaaS usage link.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.billing import BillingPeriod, UsageRecord
from app.models.identity import User
from app.models.integrations import IntegrationConnection, OutboxDeadLetter, OutboxEvent, WebhookDelivery, WebhookEndpoint
from app.models.platform import UsageMetric
from app.models.tenancy import Tenant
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
    t1, t2 = uuid.uuid4(), uuid.uuid4()
    u1 = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=t1, code=f"int-one-{suffix}", name="Int One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"int-two-{suffix}", name="Int Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"int-{suffix}@example.com", display_name="Int User"))
        metric = UsageMetric(code=f"metric-{suffix}", name="Metric", event_type="reservation.confirmed", unit="event")
        session.add(metric)
        await session.commit()
        metric_id = metric.id

    try:
        async with tenant_session(t1) as session:
            period = BillingPeriod(tenant_id=t1, year=2026, month=12, created_by=u1)
            session.add(period)
            await session.flush()
            event = OutboxEvent(
                tenant_id=t1,
                event_type="reservation.confirmed",
                occurred_at=datetime.now(timezone.utc),
                aggregate_type="reservation",
                aggregate_id=uuid.uuid4(),
            )
            session.add(event)
            await session.flush()
            session.add(
                UsageRecord(
                    tenant_id=t1,
                    billing_period_id=period.id,
                    metric_id=metric_id,
                    event_id=event.event_id,
                    event_type="reservation.confirmed",
                    aggregate_type="reservation",
                    aggregate_id=uuid.uuid4(),
                    occurred_at=datetime.now(timezone.utc),
                    unit="event",
                )
            )
            connection = IntegrationConnection(tenant_id=t1, provider="payment_processor", name="Main", created_by=u1)
            session.add(connection)
            await session.flush()
            endpoint = WebhookEndpoint(
                tenant_id=t1,
                integration_connection_id=connection.id,
                endpoint_url="https://example.com/hook",
                secret_ref="secrets/webhook/main",
                created_by=u1,
            )
            session.add(endpoint)
            await session.flush()
            session.add(WebhookDelivery(tenant_id=t1, event_id=event.event_id, endpoint_id=endpoint.id))
            event_id, endpoint_id = event.event_id, endpoint.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    WebhookDelivery(
                        tenant_id=t1,
                        event_id=event_id,
                        endpoint_id=endpoint_id,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    OutboxDeadLetter(
                        tenant_id=t1,
                        event_id=event_id,
                        reason="first",
                        dead_lettered_at=datetime.now(timezone.utc),
                    )
                )
                await session.flush()
                session.add(
                    OutboxDeadLetter(
                        tenant_id=t1,
                        event_id=event_id,
                        reason="second",
                        dead_lettered_at=datetime.now(timezone.utc),
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                await session.execute(text("UPDATE integrations.outbox_event SET status = 'published'"))

        async with tenant_session(t1) as session:
            events = (await session.execute(text("SELECT count(*) FROM integrations.outbox_event"))).scalar_one()
            assert events == 1
            usage = (await session.execute(text("SELECT count(*) FROM billing.usage_record"))).scalar_one()
            assert usage == 1
            deliveries = (await session.execute(text("SELECT count(*) FROM integrations.webhook_delivery"))).scalar_one()
            assert deliveries == 1

        async with tenant_session(t2) as session:
            events = (await session.execute(text("SELECT count(*) FROM integrations.outbox_event"))).scalar_one()
            assert events == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (WebhookDelivery, WebhookEndpoint, IntegrationConnection, OutboxDeadLetter, UsageRecord, OutboxEvent):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(BillingPeriod).where(BillingPeriod.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(UsageMetric).where(UsageMetric.id == metric_id))
            await session.execute(delete(User).where(User.id == u1))
            await session.execute(delete(Tenant).where(Tenant.id.in_([t1, t2])))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_integrations_outbox() -> None:
    asyncio.run(_run())
