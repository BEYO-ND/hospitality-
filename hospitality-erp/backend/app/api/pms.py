"""PMS reservation endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.pms import RatePlan, RatePlanVersion
from app.models.pms_reservation import Reservation
from app.schemas.pms import (
    RatePlanCreate,
    RatePlanVersionCreate,
    ReservationAction,
    ReservationCreate,
    ReservationOut,
    ReservationUpdate,
)
from app.services import pms as service
from app.services.guests import FolioError, OutstandingBalance

router = APIRouter(prefix="/api/v1", tags=["pms"])


def _out(row: Reservation) -> ReservationOut:
    return ReservationOut(
        id=row.id,
        code=row.code,
        status_code=row.status_code,
        check_in_date=row.check_in_date,
        check_out_date=row.check_out_date,
        accommodation_unit_id=row.accommodation_unit_id,
        total_amount=row.total_amount,
    )


def _conflict(exc: Exception) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Overlap, invalid reference or constraint violation",
    )


@router.get("/reservations", response_model=list[ReservationOut])
async def list_reservations(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[ReservationOut]:
    rows = (
        await session.execute(select(Reservation).order_by(Reservation.check_in_date.desc()).limit(100))
    ).scalars().all()
    return [_out(row) for row in rows]


@router.post("/reservations", response_model=ReservationOut, status_code=status.HTTP_201_CREATED)
async def create_reservation(
    payload: ReservationCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> ReservationOut:
    try:
        row = await service.create_reservation(
            session,
            tenant_id=principal.tenant_id,
            created_by=principal.user_id,
            **payload.model_dump(),
        )
    except service.UnitRequired as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except IntegrityError:
        raise _conflict(IntegrityError)
    return _out(row)


async def _transition(
    session: AsyncSession, reservation_id: uuid.UUID, to_code: str, principal: TenantPrincipal, reason: str | None
) -> ReservationOut:
    try:
        row = await service.transition_reservation(
            session, reservation_id=reservation_id, to_code=to_code, changed_by=principal.user_id, reason=reason
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reservation not found")
    except service.TransitionNotAllowed as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except service.UnitRequired as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except OutstandingBalance as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except FolioError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except IntegrityError:
        raise _conflict(IntegrityError)
    return _out(row)


@router.put("/reservations/{reservation_id}", response_model=ReservationOut)
async def update_reservation(
    reservation_id: uuid.UUID,
    payload: ReservationUpdate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.update"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> ReservationOut:
    try:
        row = await service.update_reservation(
            session,
            reservation_id=reservation_id,
            changed_by=principal.user_id,
            **payload.model_dump(exclude_none=True),
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reservation not found")
    except service.ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise _conflict(IntegrityError)
    return _out(row)


@router.post("/reservations/{reservation_id}/confirm", response_model=ReservationOut)
async def confirm_reservation(
    reservation_id: uuid.UUID,
    payload: ReservationAction,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.confirm"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> ReservationOut:
    return await _transition(session, reservation_id, "confirmed", principal, payload.reason)


@router.post("/reservations/{reservation_id}/check-in", response_model=ReservationOut)
async def check_in(
    reservation_id: uuid.UUID,
    payload: ReservationAction,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.checkin"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> ReservationOut:
    return await _transition(session, reservation_id, "checked_in", principal, payload.reason)


@router.post("/reservations/{reservation_id}/check-out", response_model=ReservationOut)
async def check_out(
    reservation_id: uuid.UUID,
    payload: ReservationAction,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.checkout"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> ReservationOut:
    return await _transition(session, reservation_id, "checked_out", principal, payload.reason)


@router.post("/reservations/{reservation_id}/cancel", response_model=ReservationOut)
async def cancel_reservation(
    reservation_id: uuid.UUID,
    payload: ReservationAction,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.cancel"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> ReservationOut:
    return await _transition(session, reservation_id, "cancelled", principal, payload.reason)


@router.get("/rate-plans")
async def list_rate_plans(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.rate_plan.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(RatePlan).order_by(RatePlan.code))).scalars().all()
    return [{"id": str(row.id), "code": row.code, "name": row.name, "status": row.status} for row in rows]


@router.post("/rate-plans", status_code=status.HTTP_201_CREATED)
async def create_rate_plan(
    payload: RatePlanCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.rate_plan.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_rate_plan(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise _conflict(IntegrityError)
    return {"id": str(row.id), "code": row.code, "status": row.status}


@router.post("/rate-plans/{rate_plan_id}/versions", status_code=status.HTTP_201_CREATED)
async def create_rate_plan_version(
    rate_plan_id: uuid.UUID,
    payload: RatePlanVersionCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.rate_plan.version"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_rate_plan_version(
            session,
            rate_plan_id=rate_plan_id,
            effective_from=payload.effective_from,
            effective_to=payload.effective_to,
            status_value=payload.status,
            cancellation_policy=payload.cancellation_policy,
            created_by=principal.user_id,
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rate plan not found")
    except service.ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(row.id), "version_no": row.version_no, "status": row.status}
