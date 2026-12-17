"""Integration test: SaaS billing ledger.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.billing import BillingPeriod, UsageRate, UsageRecord, UsageSummary
from app.models.identity import User
from app.models.integrations import OutboxEvent
from app.models.organization import Organization, Property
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
        session.add(Tenant(id=t1, code=f"bill-one-{suffix}", name="Bill One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"bill-two-{suffix}", name="Bill Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"bill-{suffix}@example.com", display_name="Bill User"))
        metric_id = (
            await session.execute(text("SELECT id FROM platform.usage_metric WHERE event_type = 'reservation.confirmed'"))
        ).scalar_one_or_none()
        created_metric = metric_id is None
        if created_metric:
            metric = UsageMetric(code=f"metric-{suffix}", name="Metric", event_type="reservation.confirmed", unit="event")
            session.add(metric)
            await session.flush()
            metric_id = metric.id
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            prop_id = prop.id
            period = BillingPeriod(tenant_id=t1, year=2026, month=12, created_by=u1)
            session.add(period)
            await session.flush()
            rate = UsageRate(
                tenant_id=t1,
                metric_id=metric_id,
                unit_price_amount=Decimal("2.0000"),
                effective_from=date(2026, 12, 1),
                created_by=u1,
            )
            session.add(rate)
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
            event_id = event.event_id
            session.add(
                UsageRecord(
                    tenant_id=t1,
                    billing_period_id=period.id,
                    metric_id=metric_id,
                    property_id=prop_id,
                    event_id=event_id,
                    event_type="reservation.confirmed",
                    aggregate_type="reservation",
                    aggregate_id=uuid.uuid4(),
                    occurred_at=datetime.now(timezone.utc),
                    unit="event",
                )
            )
            session.add(
                UsageSummary(
                    tenant_id=t1,
                    billing_period_id=period.id,
                    metric_id=metric_id,
                    usage_rate_id=rate.id,
                    event_count=1,
                    quantity=Decimal("1.0000"),
                    unit="event",
                    rate_snapshot=Decimal("2.0000"),
                    amount=Decimal("2.0000"),
                )
            )

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(BillingPeriod(tenant_id=t1, year=2026, month=12, created_by=u1))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    UsageRecord(
                        tenant_id=t1,
                        billing_period_id=(await session.execute(text("SELECT id FROM billing.billing_period"))).scalar_one(),
                        metric_id=metric_id,
                        event_id=event_id,
                        event_type="reservation.confirmed",
                        aggregate_type="reservation",
                        aggregate_id=uuid.uuid4(),
                        occurred_at=datetime.now(timezone.utc),
                        unit="event",
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            counts = (await session.execute(text("SELECT count(*) FROM billing.usage_record"))).scalar_one()
            assert counts == 1
            summary = (await session.execute(text("SELECT amount FROM billing.usage_summary"))).scalar_one()
            assert summary == Decimal("2.0000")

        async with tenant_session(t2) as session:
            periods = (await session.execute(text("SELECT count(*) FROM billing.billing_period"))).scalar_one()
            assert periods == 0

        async with get_session_factory()() as session:
            leaked = (
                await session.execute(
                    text(
                        "SELECT count(*) FROM information_schema.columns "
                        "WHERE table_schema = 'billing' AND column_name IN ('folio_id', 'journal_entry_id', 'finance_payment_id')"
                    )
                )
            ).scalar_one()
            assert leaked == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (UsageSummary, UsageRecord, OutboxEvent, UsageRate, BillingPeriod):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
                await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            if created_metric:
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


def test_saas_billing_ledger() -> None:
    asyncio.run(_run())
