"""Folio and payment endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.idempotency import IdempotentRoute
from app.models.guests import Deposit, Folio, FolioLine, FolioPayment, GuestProfile, Refund
from app.models.organization import Property
from app.models.pms_reservation import Reservation
from app.schemas.guests import (
    DepositCreate,
    FolioPaymentCreate,
    GuestProfileCreate,
    RefundCreate,
    RefundDecision,
    RefundProcess,
)
from app.services import guests as service
from app.services.guests import FolioError

router = APIRouter(prefix="/api/v1", tags=["guests"], route_class=IdempotentRoute)


@router.get("/guest-profiles")
async def list_guest_profiles(
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.profile.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await service.list_guest_profiles(session)
    return [
        {"id": str(row.id), "guest_type": row.guest_type, "name": row.company_name or f"{row.first_name or ''} {row.last_name or ''}".strip(), "status": row.status}
        for row in rows
    ]


@router.post("/guest-profiles", status_code=status.HTTP_201_CREATED)
async def create_guest_profile(
    payload: GuestProfileCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.profile.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_guest_profile(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except FolioError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate guest identity document")
    return {"id": str(row.id), "guest_type": row.guest_type, "status": row.status}


def _guest_name(row: GuestProfile | None) -> str:
    if row is None:
        return "Unknown guest"
    if row.company_name:
        return row.company_name
    return f"{row.first_name or ''} {row.last_name or ''}".strip() or "Unknown guest"


@router.get("/folios")
async def list_folios(
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.folio.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(Folio, GuestProfile, Property, Reservation)
            .outerjoin(GuestProfile, GuestProfile.id == Folio.guest_profile_id)
            .outerjoin(Property, Property.id == Folio.property_id)
            .outerjoin(Reservation, Reservation.id == Folio.reservation_id)
            .order_by(Folio.opened_at.desc())
            .limit(100)
        )
    ).all()
    result = []
    for folio, guest, prop, reservation in rows:
        result.append(
            {
                "id": str(folio.id),
                "code": folio.code,
                "status": folio.status,
                "guest_profile_id": str(folio.guest_profile_id),
                "guest_name": _guest_name(guest),
                "reservation_id": str(folio.reservation_id) if folio.reservation_id else None,
                "reservation_code": reservation.code if reservation else None,
                "property_id": str(folio.property_id),
                "property_code": prop.code if prop else "",
                "property_name": prop.name if prop else "",
                "balance": str(await service.folio_balance(session, folio.id)),
                "opened_at": folio.opened_at.isoformat(),
            }
        )
    return result


@router.get("/folios/{folio_id}")
async def get_folio(
    folio_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.folio.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    folio = await service.get_folio(session, folio_id)
    if folio is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Folio not found")
    guest = await session.get(GuestProfile, folio.guest_profile_id)
    prop = await session.get(Property, folio.property_id)
    reservation = await session.get(Reservation, folio.reservation_id) if folio.reservation_id else None
    lines = (
        await session.execute(select(FolioLine).where(FolioLine.folio_id == folio_id).order_by(FolioLine.created_at))
    ).scalars().all()
    payments = (
        await session.execute(
            select(FolioPayment).where(FolioPayment.folio_id == folio_id).order_by(FolioPayment.paid_at)
        )
    ).scalars().all()
    deposits = (
        await session.execute(select(Deposit).where(Deposit.folio_id == folio_id).order_by(Deposit.received_at))
    ).scalars().all()
    refunds = (
        await session.execute(select(Refund).where(Refund.folio_id == folio_id).order_by(Refund.created_at))
    ).scalars().all()
    balance = await service.folio_balance(session, folio_id)
    return {
        "folio": {
            "id": str(folio.id),
            "code": folio.code,
            "status": folio.status,
            "opened_at": folio.opened_at.isoformat(),
        },
        "guest_name": _guest_name(guest),
        "reservation_code": reservation.code if reservation else None,
        "property_code": prop.code if prop else "",
        "property_name": prop.name if prop else "",
        "balance": str(balance),
        "lines": [
            {
                "id": str(line.id),
                "line_type": line.line_type,
                "description": line.description,
                "quantity": str(line.quantity),
                "unit_amount": str(line.unit_amount),
                "amount": str(line.amount),
                "status": line.status,
                "reversal_of_line_id": str(line.reversal_of_line_id) if line.reversal_of_line_id else None,
                "created_at": line.created_at.isoformat(),
            }
            for line in lines
        ],
        "payments": [
            {
                "id": str(payment.id),
                "method": payment.method,
                "amount": str(payment.amount),
                "status": payment.status,
                "paid_at": payment.paid_at.isoformat(),
                "reference": payment.reference,
                "deposit_id": str(payment.deposit_id) if payment.deposit_id else None,
            }
            for payment in payments
        ],
        "deposits": [
            {
                "id": str(deposit.id),
                "amount": str(deposit.amount),
                "method": deposit.method,
                "status": deposit.status,
                "received_at": deposit.received_at.isoformat(),
                "reference": deposit.reference,
                "deposit_policy_code": deposit.deposit_policy_code,
                "applied_at": deposit.applied_at.isoformat() if deposit.applied_at else None,
            }
            for deposit in deposits
        ],
        "refunds": [
            {
                "id": str(refund.id),
                "amount": str(refund.amount),
                "reason": refund.reason,
                "status": refund.status,
                "payment_id": str(refund.payment_id) if refund.payment_id else None,
                "deposit_id": str(refund.deposit_id) if refund.deposit_id else None,
                "created_at": refund.created_at.isoformat(),
                "finance_reference": refund.finance_reference,
                "processed_at": refund.processed_at.isoformat() if refund.processed_at else None,
            }
            for refund in refunds
        ],
    }


@router.post("/folios/{folio_id}/deposits", status_code=status.HTTP_201_CREATED)
async def record_deposit(
    folio_id: uuid.UUID,
    payload: DepositCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.payment.record"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    folio = await service.get_folio(session, folio_id)
    if folio is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Folio not found")
    try:
        deposit = await service.record_deposit(
            session,
            folio=folio,
            amount=payload.amount,
            method=payload.method,
            reference=payload.reference,
            created_by=principal.user_id,
        )
    except FolioError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {
        "id": str(deposit.id),
        "amount": str(deposit.amount),
        "method": deposit.method,
        "status": deposit.status,
        "deposit_policy_code": deposit.deposit_policy_code,
        "received_at": deposit.received_at.isoformat(),
    }


@router.post("/folios/{folio_id}/payments", status_code=status.HTTP_201_CREATED)
async def post_folio_payment(
    folio_id: uuid.UUID,
    payload: FolioPaymentCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.payment.record"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    folio = await service.get_folio(session, folio_id)
    if folio is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Folio not found")
    if folio.status != "open":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Folio is not open")
    try:
        payment, balance = await service.record_payment(
            session,
            folio=folio,
            method=payload.method,
            amount=payload.amount,
            idempotency_key=payload.idempotency_key,
            created_by=principal.user_id,
            reference=payload.reference,
            allocations=[(a.folio_line_id, a.amount) for a in payload.allocations] if payload.allocations else None,
        )
    except FolioError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"payment_id": str(payment.id), "balance": str(balance)}


@router.post("/folios/{folio_id}/refunds", status_code=status.HTTP_201_CREATED)
async def request_refund(
    folio_id: uuid.UUID,
    payload: RefundCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.refund.request"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        refund = await service.request_refund(
            session,
            folio_id=folio_id,
            amount=payload.amount,
            reason=payload.reason,
            payment_id=payload.payment_id,
            deposit_id=payload.deposit_id,
            requested_by=principal.user_id,
        )
    except service.FolioError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(refund.id), "status": refund.status, "amount": str(refund.amount), "approval_id": str(refund.approval_id)}


@router.post("/refunds/{refund_id}/approve")
async def approve_refund(
    refund_id: uuid.UUID,
    payload: RefundDecision,
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.refund.approve"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        refund = await service.approve_refund(
            session, refund_id=refund_id, approver_id=principal.user_id, approve=payload.approve
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Refund not found")
    except service.FolioError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(refund.id), "status": refund.status}


@router.post("/refunds/{refund_id}/process")
async def process_refund(
    refund_id: uuid.UUID,
    payload: RefundProcess,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.refund.process"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        refund = await service.process_refund(
            session, refund_id=refund_id, finance_reference=payload.finance_reference
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Refund not found")
    except service.FolioError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(refund.id), "status": refund.status, "processed_at": refund.processed_at.isoformat() if refund.processed_at else None}


@router.post("/deposits/{deposit_id}/apply")
async def apply_deposit(
    deposit_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.deposit.apply"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        deposit = await service.apply_deposit(session, deposit_id=deposit_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deposit not found")
    except service.FolioError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(deposit.id), "status": deposit.status, "applied_at": deposit.applied_at.isoformat() if deposit.applied_at else None}


@router.post("/folios/{folio_id}/lines/{line_id}/void", status_code=status.HTTP_201_CREATED)
async def void_folio_line(
    folio_id: uuid.UUID,
    line_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.folio.void_line"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        reversal = await service.void_folio_line(session, line_id=line_id, created_by=principal.user_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Folio line not found")
    except service.FolioError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(reversal.id), "line_type": reversal.line_type, "amount": str(reversal.amount)}
