"""SaaS usage consumer and monthly aggregation (DB-14, R-14).

Runs in a verified tenant context. One usage record per billable outbox event,
deduplicated by event id, then aggregated monthly by tenant, property and metric.
"""
import uuid
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import BillingPeriod, UsageRate, UsageRecord, UsageSummary
from app.models.integrations import OutboxEvent
from app.models.platform import UsageMetric

BILLABLE_EVENT_TYPES = {
    "reservation.confirmed",
    "restaurant.order.completed",
    "laundry.job.completed",
}


async def _tenant_timezone(session: AsyncSession, tenant_id: uuid.UUID) -> ZoneInfo:
    name = (
        await session.execute(text("SELECT timezone FROM tenancy.tenant WHERE id = :id"), {"id": tenant_id})
    ).scalar_one_or_none()
    try:
        return ZoneInfo(name or "UTC")
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


async def capture_usage(session: AsyncSession, *, event: OutboxEvent) -> UsageRecord | None:
    """Create the usage record for a billable event. Idempotent by event id."""
    if event.event_type not in BILLABLE_EVENT_TYPES:
        return None
    existing = (
        await session.execute(
            select(UsageRecord).where(
                UsageRecord.tenant_id == event.tenant_id, UsageRecord.event_id == event.event_id
            )
        )
    ).scalars().first()
    if existing is not None:
        return existing

    metric = (
        await session.execute(
            select(UsageMetric).where(UsageMetric.event_type == event.event_type, UsageMetric.is_billable.is_(True))
        )
    ).scalars().first()
    if metric is None:
        return None

    occurred: datetime = event.occurred_at
    local_date = occurred.astimezone(await _tenant_timezone(session, event.tenant_id)).date()
    period = (
        await session.execute(
            select(BillingPeriod).where(
                BillingPeriod.tenant_id == event.tenant_id,
                BillingPeriod.year == local_date.year,
                BillingPeriod.month == local_date.month,
            )
        )
    ).scalars().first()
    if period is None:
        return None

    record = UsageRecord(
        tenant_id=event.tenant_id,
        billing_period_id=period.id,
        metric_id=metric.id,
        property_id=event.property_id,
        event_id=event.event_id,
        event_type=event.event_type,
        aggregate_type=event.aggregate_type,
        aggregate_id=event.aggregate_id,
        occurred_at=occurred,
        quantity=Decimal("1.0000"),
        unit=metric.unit,
    )
    session.add(record)
    await session.flush()
    return record


async def _resolve_rate(
    session: AsyncSession, *, metric_id: uuid.UUID, property_id: uuid.UUID | None, period: BillingPeriod
) -> UsageRate | None:
    period_start = datetime(period.year, period.month, 1).date()
    period_end = (datetime(period.year + (period.month == 12), (period.month % 12) + 1, 1)).date()
    conditions = [
        UsageRate.tenant_id == period.tenant_id,
        UsageRate.metric_id == metric_id,
        UsageRate.status == "active",
        UsageRate.effective_from <= period_end,
        (UsageRate.effective_to.is_(None)) | (UsageRate.effective_to >= period_start),
        (UsageRate.property_id == property_id) if property_id else UsageRate.property_id.is_(None),
    ]
    return (
        await session.execute(
            select(UsageRate).where(*conditions).order_by(UsageRate.effective_from.desc()).limit(1)
        )
    ).scalars().first()


async def aggregate_usage(session: AsyncSession, *, billing_period_id: uuid.UUID) -> list[UsageSummary]:
    """Aggregate captured records of a period into draft summaries."""
    period = await session.get(BillingPeriod, billing_period_id)
    if period is None:
        raise LookupError("Billing period not found")

    buckets = (
        await session.execute(
            select(UsageRecord.property_id, UsageRecord.metric_id, func.count(), func.sum(UsageRecord.quantity), func.min(UsageRecord.unit))
            .where(UsageRecord.billing_period_id == billing_period_id, UsageRecord.status == "captured")
            .group_by(UsageRecord.property_id, UsageRecord.metric_id)
        )
    ).all()

    summaries = []
    for property_id, metric_id, event_count, quantity, unit in buckets:
        rate = await _resolve_rate(session, metric_id=metric_id, property_id=property_id, period=period)
        if rate is None:
            continue
        existing = (
            await session.execute(
                select(UsageSummary).where(
                    UsageSummary.tenant_id == period.tenant_id,
                    UsageSummary.billing_period_id == billing_period_id,
                    UsageSummary.metric_id == metric_id,
                    UsageSummary.property_id.is_(None) if property_id is None else UsageSummary.property_id == property_id,
                )
            )
        ).scalars().first()
        if existing is not None and existing.status != "draft":
            continue
        summary = existing or UsageSummary(
            tenant_id=period.tenant_id,
            billing_period_id=billing_period_id,
            metric_id=metric_id,
            property_id=property_id,
            usage_rate_id=rate.id,
            unit=unit,
            rate_snapshot=rate.unit_price_amount,
            amount=Decimal("0"),
        )
        summary.usage_rate_id = rate.id
        summary.event_count = int(event_count)
        summary.quantity = Decimal(quantity)
        summary.rate_snapshot = rate.unit_price_amount
        summary.amount = (Decimal(quantity) * rate.unit_price_amount).quantize(Decimal("0.0001"))
        if existing is None:
            session.add(summary)
        summaries.append(summary)
        await session.execute(
            text(
                "UPDATE billing.usage_record SET status = 'aggregated' "
                "WHERE billing_period_id = :period_id AND metric_id = :metric_id "
                "AND status = 'captured' AND property_id IS NOT DISTINCT FROM :property_id"
            ),
            {"period_id": billing_period_id, "metric_id": metric_id, "property_id": property_id},
        )
    await session.flush()
    return summaries
