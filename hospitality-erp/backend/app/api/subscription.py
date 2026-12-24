"""Subscription and SaaS billing endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.idempotency import IdempotentRoute
from app.models.billing import UsageRate
from app.models.platform import Module, Plan, UsageMetric
from app.models.tenancy import Subscription
from app.schemas.subscription import (
    BillingPeriodCreate,
    InvoiceIssue,
    SubscriptionChangeCreate,
    SubscriptionCreate,
    UsageRateCreate,
)
from app.services import subscription as service

router = APIRouter(prefix="/api/v1", tags=["platform"], route_class=IdempotentRoute)


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, LookupError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    if isinstance(exc, IntegrityError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate or invalid reference")
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc) or "Conflict")


@router.get("/subscriptions")
async def list_subscriptions(
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.subscription.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(Subscription, Plan.name, Plan.code)
            .outerjoin(Plan, Plan.id == Subscription.plan_id)
            .order_by(Subscription.created_at)
        )
    ).all()
    return [
        {
            "id": str(r.Subscription.id),
            "status": r.Subscription.status,
            "base_amount": str(r.Subscription.base_amount),
            "billing_interval": r.Subscription.billing_interval,
            "plan_id": str(r.Subscription.plan_id),
            "plan_name": r.name or "",
            "plan_code": r.code or "",
            "currency_code": r.Subscription.currency_code,
            "start_date": r.Subscription.start_date.isoformat(),
            "end_date": r.Subscription.end_date.isoformat() if r.Subscription.end_date else None,
        }
        for r in rows
    ]


@router.get("/billing/plans")
async def list_billing_plans(
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.subscription.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(Plan).where(Plan.is_active.is_(True)).order_by(Plan.code))
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "code": r.code,
            "name": r.name,
            "description": r.description or "",
            "billing_interval": r.billing_interval,
        }
        for r in rows
    ]


@router.get("/billing/modules")
async def list_billing_modules(
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.subscription.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Module).order_by(Module.code))).scalars().all()
    return [
        {
            "id": str(r.id),
            "code": r.code,
            "name": r.name,
            "description": r.description or "",
            "is_core": r.is_core,
        }
        for r in rows
    ]


@router.post("/subscriptions", status_code=status.HTTP_201_CREATED)
async def create_subscription(
    payload: SubscriptionCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.subscription.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_subscription(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.post("/subscriptions/{subscription_id}/changes", status_code=status.HTTP_201_CREATED)
async def apply_change(
    subscription_id: uuid.UUID,
    payload: SubscriptionChangeCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.subscription.change"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        change = await service.apply_change(
            session,
            subscription_id=subscription_id,
            change_type=payload.change_type,
            to_value=payload.to_value,
            approved_by=principal.user_id,
            effective_at=payload.effective_at,
        )
    except (LookupError, service.SubscriptionError) as exc:
        raise _error(exc)
    return {"id": str(change.id), "change_type": change.change_type, "from_value": change.from_value}


@router.post("/billing-periods/{billing_period_id}/invoice", status_code=status.HTTP_201_CREATED)
async def issue_invoice(
    billing_period_id: uuid.UUID,
    payload: InvoiceIssue,
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.billing.issue"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        invoice = await service.issue_invoice(
            session,
            billing_period_id=billing_period_id,
            subscription_id=payload.subscription_id,
            created_by=principal.user_id,
            tax_rate=payload.tax_rate,
            tax_rule_id=payload.tax_rule_id,
        )
    except (LookupError, service.SubscriptionError, IntegrityError) as exc:
        raise _error(exc)
    return {
        "id": str(invoice.id),
        "invoice_number": invoice.invoice_number,
        "subtotal": str(invoice.subtotal_amount),
        "tax": str(invoice.tax_amount),
        "total": str(invoice.total_amount),
        "status": invoice.status,
    }


def _period(row) -> dict:
    return {
        "id": str(row.id),
        "year": row.year,
        "month": row.month,
        "status": row.status,
        "locked_at": row.locked_at.isoformat() if row.locked_at else None,
        "closed_at": row.closed_at.isoformat() if row.closed_at else None,
    }


@router.get("/billing-periods")
async def list_billing_periods(
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.billing.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    return [_period(row) for row in await service.list_billing_periods(session)]


@router.post("/billing-periods", status_code=status.HTTP_201_CREATED)
async def create_billing_period(
    payload: BillingPeriodCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.billing.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_billing_period(
            session, tenant_id=principal.tenant_id, year=payload.year, month=payload.month, created_by=principal.user_id
        )
    except service.SubscriptionError as exc:
        raise _error(exc)
    except IntegrityError as exc:
        raise _error(exc)
    return _period(row)


@router.post("/billing-periods/{billing_period_id}/lock")
async def lock_billing_period(
    billing_period_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.billing.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.lock_billing_period(session, period_id=billing_period_id)
    except (LookupError, service.SubscriptionError) as exc:
        raise _error(exc)
    return _period(row)


@router.post("/billing-periods/{billing_period_id}/close")
async def close_billing_period(
    billing_period_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.billing.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.close_billing_period(session, period_id=billing_period_id, closed_by=principal.user_id)
    except (LookupError, service.SubscriptionError) as exc:
        raise _error(exc)
    return _period(row)


@router.get("/usage-metrics")
async def list_usage_metrics(
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.billing.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(UsageMetric).order_by(UsageMetric.code))).scalars().all()
    return [{"id": str(r.id), "code": r.code, "event_type": r.event_type, "unit": r.unit, "is_billable": r.is_billable} for r in rows]


@router.get("/usage-rates")
async def list_usage_rates(
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.billing.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(UsageRate).order_by(UsageRate.effective_from.desc()))
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "metric_id": str(r.metric_id),
            "property_id": str(r.property_id) if r.property_id else None,
            "unit_price_amount": str(r.unit_price_amount),
            "effective_from": r.effective_from.isoformat(),
            "effective_to": r.effective_to.isoformat() if r.effective_to else None,
            "status": r.status,
        }
        for r in rows
    ]


@router.post("/usage-rates", status_code=status.HTTP_201_CREATED)
async def create_usage_rate(
    payload: UsageRateCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("platform.billing.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    duplicate = (
        await session.execute(
            text(
                "SELECT 1 FROM billing.usage_rate WHERE tenant_id = :tenant_id AND metric_id = :metric_id "
                "AND property_id IS NOT DISTINCT FROM :property_id AND effective_from = :effective_from"
            ),
            {
                "tenant_id": principal.tenant_id,
                "metric_id": payload.metric_id,
                "property_id": payload.property_id,
                "effective_from": payload.effective_from,
            },
        )
    ).first()
    if duplicate is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A rate already exists for that scope and date")
    try:
        row = await service.create_usage_rate(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except service.SubscriptionError as exc:
        raise _error(exc)
    return {"id": str(row.id), "unit_price_amount": str(row.unit_price_amount)}
