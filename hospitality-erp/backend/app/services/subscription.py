"""Subscription and SaaS invoice services (DB-01/DB-14, R-06)."""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.billing import BillingPeriod, SaasInvoice, SaasInvoiceLine, UsageRate, UsageSummary
from app.models.tenancy import Subscription, SubscriptionChange, SubscriptionModule, SubscriptionPropertyFee


class SubscriptionError(Exception):
    """Base class for subscription failures."""


async def create_subscription(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    plan_id: uuid.UUID,
    billing_interval: str,
    base_amount: Decimal,
    currency_code: str,
    start_date: date,
    created_by: uuid.UUID,
) -> Subscription:
    row = Subscription(
        tenant_id=tenant_id,
        plan_id=plan_id,
        status="trial",
        billing_interval=billing_interval,
        base_amount=base_amount,
        currency_code=currency_code,
        start_date=start_date,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def list_subscriptions(session: AsyncSession) -> list[Subscription]:
    return list((await session.execute(select(Subscription).order_by(Subscription.created_at))).scalars().all())


async def apply_change(
    session: AsyncSession,
    *,
    subscription_id: uuid.UUID,
    change_type: str,
    to_value: dict,
    approved_by: uuid.UUID,
    effective_at: datetime | None = None,
) -> SubscriptionChange:
    """Apply a change to the current state and append an immutable snapshot."""
    subscription = await session.get(Subscription, subscription_id)
    if subscription is None:
        raise LookupError("Subscription not found")
    now = effective_at or datetime.now(timezone.utc)
    from_value: dict = {}

    if change_type == "plan_change":
        if "plan_id" not in to_value:
            raise SubscriptionError("plan_change requires plan_id")
        from_value = {"plan_id": str(subscription.plan_id), "base_amount": str(subscription.base_amount)}
        subscription.plan_id = uuid.UUID(to_value["plan_id"])
        if "base_amount" in to_value:
            subscription.base_amount = Decimal(to_value["base_amount"])
        if "billing_interval" in to_value:
            subscription.billing_interval = to_value["billing_interval"]
    elif change_type == "status_change":
        if to_value.get("status") not in ("trial", "active", "suspended", "cancelled", "expired"):
            raise SubscriptionError("Invalid subscription status")
        from_value = {"status": subscription.status}
        subscription.status = to_value["status"]
    elif change_type == "module_toggle":
        module_id = uuid.UUID(to_value["module_id"])
        enabled = bool(to_value.get("is_enabled", True))
        row = (
            await session.execute(
                select(SubscriptionModule).where(
                    SubscriptionModule.tenant_id == subscription.tenant_id,
                    SubscriptionModule.subscription_id == subscription.id,
                    SubscriptionModule.module_id == module_id,
                )
            )
        ).scalars().first()
        if row is None:
            row = SubscriptionModule(
                tenant_id=subscription.tenant_id, subscription_id=subscription.id, module_id=module_id
            )
            session.add(row)
        from_value = {"module_id": str(module_id), "is_enabled": row.is_enabled}
        row.is_enabled = enabled
        row.fee_amount = Decimal(to_value["fee_amount"]) if to_value.get("fee_amount") is not None else row.fee_amount
        if enabled:
            row.enabled_at = now
            row.disabled_at = None
        else:
            row.disabled_at = now
    elif change_type in ("property_add", "property_remove"):
        property_id = uuid.UUID(to_value["property_id"])
        active = (
            await session.execute(
                select(SubscriptionPropertyFee).where(
                    SubscriptionPropertyFee.tenant_id == subscription.tenant_id,
                    SubscriptionPropertyFee.subscription_id == subscription.id,
                    SubscriptionPropertyFee.property_id == property_id,
                    SubscriptionPropertyFee.effective_to.is_(None),
                )
            )
        ).scalars().first()
        from_value = {"property_id": str(property_id), "active": active is not None}
        if change_type == "property_add":
            if active is None:
                session.add(
                    SubscriptionPropertyFee(
                        tenant_id=subscription.tenant_id,
                        subscription_id=subscription.id,
                        property_id=property_id,
                        amount=Decimal(to_value["amount"]),
                        effective_from=now.date(),
                    )
                )
        elif active is not None:
            active.effective_to = now.date()
    else:
        raise SubscriptionError("Unknown change type")

    change = SubscriptionChange(
        tenant_id=subscription.tenant_id,
        subscription_id=subscription.id,
        change_type=change_type,
        from_value=from_value,
        to_value=to_value,
        effective_at=now,
        approved_by=approved_by,
    )
    session.add(change)
    await session.flush()
    return change


async def issue_invoice(
    session: AsyncSession,
    *,
    billing_period_id: uuid.UUID,
    subscription_id: uuid.UUID,
    created_by: uuid.UUID,
    tax_rate: Decimal = Decimal("0"),
    tax_rule_id: uuid.UUID | None = None,
) -> SaasInvoice:
    period = await session.get(BillingPeriod, billing_period_id)
    if period is None:
        raise LookupError("Billing period not found")
    if period.status != "open":
        raise SubscriptionError("Billing period is not open")
    subscription = await session.get(Subscription, subscription_id)
    if subscription is None:
        raise LookupError("Subscription not found")
    existing = (
        await session.execute(
            select(SaasInvoice).where(
                SaasInvoice.tenant_id == period.tenant_id,
                SaasInvoice.subscription_id == subscription_id,
                SaasInvoice.billing_period_id == billing_period_id,
                SaasInvoice.invoice_type == "regular",
            )
        )
    ).scalars().first()
    if existing is not None:
        raise SubscriptionError("A regular invoice already exists for this subscription and period")

    invoice = SaasInvoice(
        tenant_id=period.tenant_id,
        subscription_id=subscription_id,
        billing_period_id=billing_period_id,
        invoice_number=f"SI-{period.year}{period.month:02d}-{uuid.uuid4().hex[:6].upper()}",
        invoice_type="regular",
        issue_date=date.today(),
        subtotal_amount=Decimal("0"),
        tax_amount=Decimal("0"),
        total_amount=Decimal("0"),
        amount_paid=Decimal("0"),
        balance_amount=Decimal("0"),
        created_by=created_by,
    )
    session.add(invoice)
    await session.flush()

    lines: list[dict] = [
        {"line_type": "base", "description": "Base subscription", "amount": subscription.base_amount}
    ]
    property_fees = (
        await session.execute(
            select(SubscriptionPropertyFee).where(
                SubscriptionPropertyFee.subscription_id == subscription_id,
                SubscriptionPropertyFee.effective_from <= date(period.year, period.month, 28),
                (SubscriptionPropertyFee.effective_to.is_(None))
                | (SubscriptionPropertyFee.effective_to >= date(period.year, period.month, 1)),
            )
        )
    ).scalars().all()
    for fee in property_fees:
        lines.append(
            {
                "line_type": "property_fee",
                "description": "Property fee",
                "amount": fee.amount,
                "source_property_id": fee.property_id,
            }
        )
    modules = (
        await session.execute(
            select(SubscriptionModule).where(
                SubscriptionModule.subscription_id == subscription_id,
                SubscriptionModule.is_enabled.is_(True),
                SubscriptionModule.fee_amount.is_not(None),
            )
        )
    ).scalars().all()
    for module in modules:
        lines.append(
            {
                "line_type": "module_fee",
                "description": "Module fee",
                "amount": module.fee_amount,
                "source_module_id": module.module_id,
            }
        )
    summaries = (
        await session.execute(
            select(UsageSummary).where(
                UsageSummary.tenant_id == period.tenant_id,
                UsageSummary.billing_period_id == billing_period_id,
                UsageSummary.status == "finalized",
            )
        )
    ).scalars().all()
    for summary in summaries:
        lines.append(
            {
                "line_type": "usage",
                "description": f"Usage {summary.unit}",
                "amount": summary.amount,
                "usage_summary_id": summary.id,
            }
        )

    subtotal = Decimal("0")
    for index, line in enumerate(lines, start=1):
        amount = Decimal(line["amount"]).quantize(Decimal("0.0001"))
        tax_amount = (amount * tax_rate).quantize(Decimal("0.0001"))
        session.add(
            SaasInvoiceLine(
                tenant_id=period.tenant_id,
                invoice_id=invoice.id,
                line_no=index,
                line_type=line["line_type"],
                description=line["description"],
                quantity=Decimal("1.0000"),
                unit_rate=amount,
                amount=amount,
                tax_rule_id=tax_rule_id,
                tax_rate=tax_rate,
                tax_amount=tax_amount,
                source_property_id=line.get("source_property_id"),
                source_module_id=line.get("source_module_id"),
                usage_summary_id=line.get("usage_summary_id"),
            )
        )
        subtotal += amount
    for summary in summaries:
        summary.status = "billed"
        summary.billed_at = datetime.now(timezone.utc)

    tax = (subtotal * tax_rate).quantize(Decimal("0.0001"))
    invoice.subtotal_amount = subtotal
    invoice.tax_amount = tax
    invoice.total_amount = subtotal + tax
    invoice.balance_amount = invoice.total_amount
    invoice.status = "issued"
    invoice.issued_at = datetime.now(timezone.utc)
    await session.flush()
    return invoice


async def create_billing_period(
    session: AsyncSession, *, tenant_id: uuid.UUID, year: int, month: int, created_by: uuid.UUID
) -> BillingPeriod:
    if not 1 <= month <= 12:
        raise SubscriptionError("Month must be between 1 and 12")
    row = BillingPeriod(tenant_id=tenant_id, year=year, month=month, created_by=created_by)
    session.add(row)
    await session.flush()
    return row


async def list_billing_periods(session: AsyncSession) -> list[BillingPeriod]:
    return list(
        (await session.execute(select(BillingPeriod).order_by(BillingPeriod.year.desc(), BillingPeriod.month.desc())))
        .scalars()
        .all()
    )


async def lock_billing_period(session: AsyncSession, *, period_id: uuid.UUID) -> BillingPeriod:
    period = await session.get(BillingPeriod, period_id)
    if period is None:
        raise LookupError("Billing period not found")
    if period.status != "open":
        raise SubscriptionError("Only an open billing period can be locked")
    period.status = "locked"
    period.locked_at = datetime.now(timezone.utc)
    await session.flush()
    return period


async def close_billing_period(
    session: AsyncSession, *, period_id: uuid.UUID, closed_by: uuid.UUID
) -> BillingPeriod:
    period = await session.get(BillingPeriod, period_id)
    if period is None:
        raise LookupError("Billing period not found")
    if period.status != "locked":
        raise SubscriptionError("Only a locked billing period can be closed")
    period.status = "closed"
    period.closed_at = datetime.now(timezone.utc)
    period.closed_by = closed_by
    await session.flush()
    return period


async def create_usage_rate(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    metric_id: uuid.UUID,
    unit_price_amount: Decimal,
    effective_from: date,
    created_by: uuid.UUID,
    property_id: uuid.UUID | None = None,
    effective_to: date | None = None,
) -> UsageRate:
    if unit_price_amount < 0:
        raise SubscriptionError("Unit price cannot be negative")
    row = UsageRate(
        tenant_id=tenant_id,
        metric_id=metric_id,
        property_id=property_id,
        unit_price_amount=unit_price_amount,
        effective_from=effective_from,
        effective_to=effective_to,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row
