"""Folio and payment endpoints."""
import uuid
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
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
    GuestProfileUpdate,
    RefundCreate,
    RefundDecision,
    RefundProcess,
)
from app.services import guests as service
from app.services.authorization import effective_permissions
from app.services.guests import FolioError

router = APIRouter(prefix="/api/v1", tags=["guests"], route_class=IdempotentRoute)


def _profile_json(row: GuestProfile) -> dict:
    return {
        "id": str(row.id),
        "guest_type": row.guest_type,
        "name": service.guest_display_name(row),
        "first_name": row.first_name,
        "last_name": row.last_name,
        "company_name": row.company_name,
        "email": row.email,
        "phone": row.phone,
        "id_type": row.id_type,
        "id_number": row.id_number,
        "date_of_birth": row.date_of_birth.isoformat() if row.date_of_birth else None,
        "address": row.address,
        "preferences": row.preferences,
        "status": row.status,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


@router.get("/guest-profiles")
async def list_guest_profiles(
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.profile.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    q: str | None = Query(default=None, max_length=120),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[dict]:
    rows = await service.list_guest_profiles(session, q=q, status=status_filter, limit=limit, offset=offset)
    return [_profile_json(row) for row in rows]


@router.get("/guest-profiles/duplicates")
async def find_duplicate_guests(
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.profile.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    email: str | None = Query(default=None, max_length=255),
    phone: str | None = Query(default=None, max_length=40),
    id_number: str | None = Query(default=None, max_length=80),
    exclude_id: uuid.UUID | None = Query(default=None),
) -> list[dict]:
    matches = await service.find_duplicate_guests(
        session, email=email, phone=phone, id_number=id_number, exclude_id=exclude_id
    )
    return [
        {
            "id": str(row.id),
            "name": service.guest_display_name(row),
            "guest_type": row.guest_type,
            "email": row.email,
            "phone": row.phone,
            "id_type": row.id_type,
            "id_number": row.id_number,
            "status": row.status,
            "match_reasons": reasons,
        }
        for row, reasons in matches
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
    return _profile_json(row)


@router.get("/guest-profiles/{guest_id}")
async def get_guest_profile(
    guest_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.profile.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    profile = await service.get_guest_profile(session, guest_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest profile not found")
    granted = await effective_permissions(session, principal.membership_id)
    can_folios = "guests.folio.read" in granted
    can_reservations = "pms.reservation.read" in granted
    related = await service.guest_related(session, guest_id)

    reservations = (
        [
            {
                "id": str(reservation.id),
                "code": reservation.code,
                "status_code": reservation.status_code,
                "property_id": str(reservation.property_id),
                "property_code": prop.code if prop else "",
                "property_name": prop.name if prop else "",
                "check_in_date": reservation.check_in_date.isoformat(),
                "check_out_date": reservation.check_out_date.isoformat(),
                "total_amount": str(reservation.total_amount),
                "adults": reservation.adults,
                "children": reservation.children,
            }
            for reservation, prop in related["reservations"]
        ]
        if can_reservations
        else []
    )
    folios = (
        [
            {
                "id": str(folio.id),
                "code": folio.code,
                "status": folio.status,
                "reservation_id": str(folio.reservation_id) if folio.reservation_id else None,
                "reservation_code": reservation.code if reservation else None,
                "property_id": str(folio.property_id),
                "property_code": prop.code if prop else "",
                "property_name": prop.name if prop else "",
                "balance": str(balance),
                "opened_at": folio.opened_at.isoformat(),
                "closed_at": folio.closed_at.isoformat() if folio.closed_at else None,
            }
            for folio, prop, reservation, balance in related["folios"]
        ]
        if can_folios
        else []
    )
    refunds = (
        [
            {
                "id": str(refund.id),
                "folio_id": str(refund.folio_id),
                "folio_code": folio_code,
                "amount": str(refund.amount),
                "reason": refund.reason,
                "status": refund.status,
                "created_at": refund.created_at.isoformat(),
                "processed_at": refund.processed_at.isoformat() if refund.processed_at else None,
                "finance_reference": refund.finance_reference,
            }
            for refund, folio_code in related["refunds"]
        ]
        if can_folios
        else []
    )
    deposits = (
        [
            {
                "id": str(deposit.id),
                "folio_id": str(deposit.folio_id) if deposit.folio_id else None,
                "folio_code": folio_code,
                "amount": str(deposit.amount),
                "method": deposit.method,
                "status": deposit.status,
                "received_at": deposit.received_at.isoformat(),
                "reference": deposit.reference,
                "deposit_policy_code": deposit.deposit_policy_code,
            }
            for deposit, folio_code in related["deposits"]
        ]
        if can_folios
        else []
    )
    open_folios = [row for row in folios if row["status"] == "open"]
    return {
        "profile": _profile_json(profile),
        "can_view_reservations": can_reservations,
        "can_view_folios": can_folios,
        "summary": {
            "reservations_count": len(reservations),
            "completed_stays": sum(1 for row in reservations if row["status_code"] == "checked_out"),
            "upcoming_stays": sum(1 for row in reservations if row["status_code"] in ("tentative", "confirmed")),
            "open_folios": len(open_folios),
            "outstanding_balance": str(sum((Decimal(row["balance"]) for row in open_folios), Decimal("0"))),
            "processed_refunds_total": str(
                sum((Decimal(row["amount"]) for row in refunds if row["status"] == "processed"), Decimal("0"))
            ),
        },
        "reservations": reservations,
        "folios": folios,
        "refunds": refunds,
        "deposits": deposits,
    }


@router.patch("/guest-profiles/{guest_id}")
async def update_guest_profile(
    guest_id: uuid.UUID,
    payload: GuestProfileUpdate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.profile.update"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    profile = await service.get_guest_profile(session, guest_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest profile not found")
    try:
        row = await service.update_guest_profile(
            session, profile=profile, changes=payload.model_dump(exclude_unset=True)
        )
    except FolioError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate guest identity document")
    return _profile_json(row)


def _guest_name(row: GuestProfile | None) -> str:
    return service.guest_display_name(row)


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
        "guest_profile_id": str(folio.guest_profile_id),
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
