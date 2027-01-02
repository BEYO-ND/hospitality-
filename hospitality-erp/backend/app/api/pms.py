"""PMS reservation endpoints."""
import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.concurrency import ensure_version
from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.guests import GuestProfile
from app.models.organization import Property
from app.models.pms import AccommodationUnit, Rate, RatePlan
from app.models.pms_reservation import Reservation
from app.schemas.pms import (
    AccommodationCategoryCreate,
    AccommodationUnitCreate,
    AccommodationUnitUpdate,
    AvailabilityBlockCreate,
    RateCreate,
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


def _guest_name(guest: GuestProfile | None) -> str | None:
    if guest is None:
        return None
    if guest.guest_type == "company":
        return guest.company_name or guest.email or guest.phone
    parts = [part for part in [guest.first_name, guest.last_name] if part]
    return " ".join(parts) or guest.company_name or guest.email or guest.phone


def _out(row: Reservation, *, guest: GuestProfile | None = None, prop: Property | None = None) -> ReservationOut:
    return ReservationOut(
        id=row.id,
        code=row.code,
        status_code=row.status_code,
        property_id=row.property_id,
        property_code=prop.code if prop else None,
        property_name=prop.name if prop else None,
        guest_profile_id=row.guest_profile_id,
        guest_name=_guest_name(guest),
        guest_email=guest.email if guest else None,
        guest_phone=guest.phone if guest else None,
        check_in_date=row.check_in_date,
        check_out_date=row.check_out_date,
        accommodation_unit_id=row.accommodation_unit_id,
        total_amount=row.total_amount,
        version=row.version,
        adults=row.adults,
        children=row.children,
        source=row.source,
    )


async def _load_reservation_context(
    session: AsyncSession, rows: list[Reservation]
) -> tuple[dict[uuid.UUID, GuestProfile], dict[uuid.UUID, Property]]:
    if not rows:
        return {}, {}
    guest_ids = {row.guest_profile_id for row in rows}
    property_ids = {row.property_id for row in rows}
    guests = (
        await session.execute(select(GuestProfile).where(GuestProfile.id.in_(guest_ids)))
    ).scalars().all()
    props = (
        await session.execute(select(Property).where(Property.id.in_(property_ids)))
    ).scalars().all()
    return {g.id: g for g in guests}, {p.id: p for p in props}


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
    guests, props = await _load_reservation_context(session, rows)
    return [_out(row, guest=guests.get(row.guest_profile_id), prop=props.get(row.property_id)) for row in rows]


@router.get("/reservations/{reservation_id}", response_model=ReservationOut)
async def get_reservation(
    reservation_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> ReservationOut:
    row = await session.get(Reservation, reservation_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reservation not found")
    guests, props = await _load_reservation_context(session, [row])
    return _out(row, guest=guests.get(row.guest_profile_id), prop=props.get(row.property_id))


@router.get("/reservations/{reservation_id}/history")
async def get_reservation_history(
    reservation_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    from app.models.pms_reservation import ReservationChange

    if await session.get(Reservation, reservation_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reservation not found")
    rows = (
        await session.execute(
            select(ReservationChange)
            .where(ReservationChange.reservation_id == reservation_id)
            .order_by(ReservationChange.changed_at.desc())
        )
    ).scalars().all()
    return [
        {
            "id": str(row.id),
            "change_type": row.change_type,
            "from_values": row.from_values,
            "to_values": row.to_values,
            "old_status_code": row.old_status_code,
            "new_status_code": row.new_status_code,
            "reason": row.reason,
            "changed_at": row.changed_at.isoformat(),
            "changed_by": str(row.changed_by),
        }
        for row in rows
    ]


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
    except service.ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise _conflict(IntegrityError)
    guests, props = await _load_reservation_context(session, [row])
    return _out(row, guest=guests.get(row.guest_profile_id), prop=props.get(row.property_id))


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
    except service.ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except OutstandingBalance as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except FolioError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except IntegrityError:
        raise _conflict(IntegrityError)
    guests, props = await _load_reservation_context(session, [row])
    return _out(row, guest=guests.get(row.guest_profile_id), prop=props.get(row.property_id))


@router.put("/reservations/{reservation_id}", response_model=ReservationOut)
async def update_reservation(
    reservation_id: uuid.UUID,
    payload: ReservationUpdate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.update"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> ReservationOut:
    reservation = await session.get(Reservation, reservation_id)
    if reservation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reservation not found")
    ensure_version(reservation, payload.version)
    try:
        row = await service.update_reservation(
            session,
            reservation_id=reservation_id,
            changed_by=principal.user_id,
            **payload.model_dump(exclude_none=True, exclude={"version"}),
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reservation not found")
    except service.ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise _conflict(IntegrityError)
    guests, props = await _load_reservation_context(session, [row])
    return _out(row, guest=guests.get(row.guest_profile_id), prop=props.get(row.property_id))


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


@router.post("/reservations/{reservation_id}/no-show", response_model=ReservationOut)
async def mark_no_show(
    reservation_id: uuid.UUID,
    payload: ReservationAction,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.reservation.no_show"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> ReservationOut:
    return await _transition(session, reservation_id, "no_show", principal, payload.reason)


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


@router.get("/rate-plan-versions/{version_id}/rates")
async def list_rates(
    version_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.rate.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(Rate).where(Rate.rate_plan_version_id == version_id).order_by(Rate.accommodation_category_id, Rate.amount)
        )
    ).scalars().all()
    return [
        {
            "id": str(row.id),
            "accommodation_category_id": str(row.accommodation_category_id),
            "season_id": str(row.season_id) if row.season_id else None,
            "amount": str(row.amount),
            "min_stay_nights": row.min_stay_nights,
            "max_stay_nights": row.max_stay_nights,
            "status": row.status,
        }
        for row in rows
    ]


@router.post("/rate-plan-versions/{version_id}/rates", status_code=status.HTTP_201_CREATED)
async def create_rate(
    version_id: uuid.UUID,
    payload: RateCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.rate.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_rate(
            session,
            rate_plan_version_id=version_id,
            accommodation_category_id=payload.accommodation_category_id,
            amount=payload.amount,
            min_stay_nights=payload.min_stay_nights,
            max_stay_nights=payload.max_stay_nights,
            season_id=payload.season_id,
            status_value=payload.status,
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rate plan version not found")
    except service.ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise _conflict(IntegrityError)
    return {"id": str(row.id), "amount": str(row.amount)}


@router.get("/rates/quote")
async def quote_rate(
    property_id: uuid.UUID,
    accommodation_category_id: uuid.UUID,
    check_in: date,
    check_out: date,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.rate.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        amount = await service.quote_rate(
            session,
            tenant_id=principal.tenant_id,
            property_id=property_id,
            accommodation_category_id=accommodation_category_id,
            check_in=check_in,
            check_out=check_out,
        )
    except service.ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    if amount is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No rate available for the stay")
    return {"nightly_amount": str(amount), "nights": (check_out - check_in).days, "total": str(amount * (check_out - check_in).days)}


@router.post("/rate-plan-versions/{version_id}/activate")
async def activate_rate_plan_version(
    version_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.rate_plan.version"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.activate_rate_plan_version(session, version_id=version_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rate plan version not found")
    except service.ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(row.id), "status": row.status, "effective_from": row.effective_from.isoformat(), "effective_to": row.effective_to.isoformat() if row.effective_to else None}


@router.get("/availability-blocks")
async def list_availability_blocks(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.availability_block.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    from app.models.pms_reservation import AvailabilityBlock

    rows = (await session.execute(select(AvailabilityBlock).order_by(AvailabilityBlock.start_date.desc()).limit(100))).scalars().all()
    return [
        {
            "id": str(row.id),
            "accommodation_unit_id": str(row.accommodation_unit_id),
            "start_date": row.start_date.isoformat(),
            "end_date": row.end_date.isoformat(),
            "reason": row.reason,
            "status": row.status,
        }
        for row in rows
    ]


@router.post("/availability-blocks", status_code=status.HTTP_201_CREATED)
async def create_availability_block(
    payload: AvailabilityBlockCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.availability_block.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_availability_block(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Accommodation unit not found")
    except service.ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(row.id), "status": row.status}


@router.post("/availability-blocks/{block_id}/release")
async def release_availability_block(
    block_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.availability_block.release"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.release_availability_block(session, block_id=block_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Availability block not found")
    except service.ReservationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(row.id), "status": row.status}


@router.get("/accommodation-categories")
async def list_accommodation_categories(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.category.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    property_id: uuid.UUID | None = None,
) -> list[dict]:
    rows = await service.list_accommodation_categories(session, property_id=property_id)
    return [
        {"id": str(row.id), "property_id": str(row.property_id), "code": row.code, "name": row.name, "category_type": row.category_type}
        for row in rows
    ]


@router.post("/accommodation-categories", status_code=status.HTTP_201_CREATED)
async def create_accommodation_category(
    payload: AccommodationCategoryCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.category.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_accommodation_category(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise _conflict(IntegrityError)
    return {"id": str(row.id), "code": row.code}


@router.get("/accommodation-units")
async def list_accommodation_units(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.unit.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    property_id: uuid.UUID | None = None,
) -> list[dict]:
    rows = await service.list_accommodation_units(session, property_id=property_id)
    return [
        {
            "id": str(row.id),
            "property_id": str(row.property_id),
            "accommodation_category_id": str(row.accommodation_category_id),
            "code": row.code,
            "name": row.name,
            "status": row.status,
            "floor": row.floor,
            "building_id": str(row.building_id) if row.building_id else None,
            "floor_id": str(row.floor_id) if row.floor_id else None,
        }
        for row in rows
    ]


@router.post("/accommodation-units", status_code=status.HTTP_201_CREATED)
async def create_accommodation_unit(
    payload: AccommodationUnitCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.unit.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_accommodation_unit(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise _conflict(IntegrityError)
    return {"id": str(row.id), "code": row.code}


@router.patch("/accommodation-units/{unit_id}")
async def update_accommodation_unit(
    unit_id: uuid.UUID,
    payload: AccommodationUnitUpdate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.unit.update"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await session.get(AccommodationUnit, unit_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found")
    data = payload.model_dump(exclude_unset=True)
    if "building_id" in data and data["building_id"] is not None:
        from app.models.pms_layout import Building
        b = await session.get(Building, data["building_id"])
        if b is None or b.property_id != row.property_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Building does not belong to this property")
    if "floor_id" in data and data["floor_id"] is not None:
        from app.models.pms_layout import Floor
        f = await session.get(Floor, data["floor_id"])
        if f is None or f.property_id != row.property_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Floor does not belong to this property")
        building_id = data.get("building_id", row.building_id)
        if building_id and f.building_id != building_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Floor does not belong to the selected building")
    for k, v in data.items():
        setattr(row, k, v)
    await session.flush()
    return {"id": str(row.id), "code": row.code}
