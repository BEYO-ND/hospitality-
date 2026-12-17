"""Folio and payment endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.guests import Folio, FolioLine, FolioPayment
from app.schemas.guests import FolioPaymentCreate, GuestProfileCreate
from app.services import guests as service
from app.services.guests import FolioError

router = APIRouter(prefix="/api/v1", tags=["guests"])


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


@router.get("/folios")
async def list_folios(
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.folio.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(Folio).order_by(Folio.opened_at.desc()).limit(100))
    ).scalars().all()
    return [
        {
            "id": str(row.id),
            "code": row.code,
            "status": row.status,
            "guest_profile_id": str(row.guest_profile_id),
            "reservation_id": str(row.reservation_id) if row.reservation_id else None,
        }
        for row in rows
    ]


@router.get("/folios/{folio_id}")
async def get_folio(
    folio_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("guests.folio.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    folio = await service.get_folio(session, folio_id)
    if folio is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Folio not found")
    lines = (
        await session.execute(select(FolioLine).where(FolioLine.folio_id == folio_id).order_by(FolioLine.created_at))
    ).scalars().all()
    payments = (
        await session.execute(
            select(FolioPayment).where(FolioPayment.folio_id == folio_id).order_by(FolioPayment.paid_at)
        )
    ).scalars().all()
    balance = await service.folio_balance(session, folio_id)
    return {
        "folio": {"id": str(folio.id), "code": folio.code, "status": folio.status},
        "balance": str(balance),
        "lines": [
            {"id": str(line.id), "line_type": line.line_type, "amount": str(line.amount), "status": line.status}
            for line in lines
        ],
        "payments": [
            {"id": str(payment.id), "method": payment.method, "amount": str(payment.amount), "status": payment.status}
            for payment in payments
        ],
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
