"""Subscription and SaaS billing endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.schemas.subscription import BillingPeriodCreate, InvoiceIssue, SubscriptionChangeCreate, SubscriptionCreate
from app.services import subscription as service

router = APIRouter(prefix="/api/v1", tags=["platform"])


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
    rows = await service.list_subscriptions(session)
    return [{"id": str(r.id), "status": r.status, "base_amount": str(r.base_amount), "billing_interval": r.billing_interval} for r in rows]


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
