"""Public website booking engine + admin management endpoints."""
from __future__ import annotations

import uuid
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.models.organization import Property
from app.models.pms import AccommodationCategory, AccommodationUnit
from app.schemas.base import ApiModel
from app.models.integrations import WebsiteConnection
from app.services import website_booking as service

public_router = APIRouter(prefix="/api/v1/public/booking", tags=["public-booking"])
admin_router = APIRouter(prefix="/api/v1", tags=["website-booking"])


# ---------- schemas ----------

class WebsiteConnectionCreate(ApiModel):
    property_id: uuid.UUID
    name: str = Field(min_length=1, max_length=160)
    website_domain: str | None = None
    allowed_origins: list[str] = []
    booking_mode: str = "request_to_book"
    config: dict[str, Any] = {}


class WebsiteConnectionUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    website_domain: str | None = None
    allowed_origins: list[str] | None = None
    booking_mode: str | None = None
    status: str | None = None
    config: dict[str, Any] | None = None


class WebsiteConnectionOut(ApiModel):
    id: uuid.UUID
    property_id: uuid.UUID
    property_name: str | None = None
    name: str
    website_domain: str | None
    allowed_origins: list[str]
    booking_mode: str
    status: str
    api_key_prefix: str
    config: dict[str, Any]
    last_used_at: str | None = None
    created_at: str


class WebsiteConnectionCreated(WebsiteConnectionOut):
    api_key: str


class PublicAvailabilityQuery(ApiModel):
    check_in_date: date
    check_out_date: date
    adults: int = Field(default=1, ge=1)
    children: int = Field(default=0, ge=0)
    accommodation_category_id: uuid.UUID | None = None
    accommodation_unit_id: uuid.UUID | None = None


class PublicBookingRequestCreate(ApiModel):
    check_in_date: date
    check_out_date: date
    adults: int = Field(default=1, ge=1)
    children: int = Field(default=0, ge=0)
    accommodation_category_id: uuid.UUID | None = None
    accommodation_unit_id: uuid.UUID | None = None
    guest_first_name: str = Field(min_length=1, max_length=120)
    guest_last_name: str = Field(min_length=1, max_length=120)
    guest_email: str | None = Field(default=None, max_length=255)
    guest_phone: str | None = Field(default=None, max_length=60)
    guest_country: str | None = Field(default=None, max_length=80)
    special_requests: str | None = Field(default=None, max_length=4000)
    currency_code: str | None = Field(default="LKR", max_length=3)
    idempotency_key: str | None = Field(default=None, max_length=120)


class PublicBookingResponse(ApiModel):
    request_id: uuid.UUID
    status: str
    payment_status: str
    property_name: str | None = None
    check_in_date: date
    check_out_date: date
    total_amount: str
    deposit_amount: str
    currency_code: str
    message: str


class BookingRequestOut(ApiModel):
    id: uuid.UUID
    property_id: uuid.UUID
    property_name: str | None = None
    website_connection_id: uuid.UUID
    website_connection_name: str | None = None
    reservation_id: uuid.UUID | None
    reservation_code: str | None = None
    request_status: str
    payment_status: str
    source: str
    booking_mode: str
    guest_first_name: str
    guest_last_name: str
    guest_email: str | None
    guest_phone: str | None
    guest_country: str | None
    check_in_date: date
    check_out_date: date
    adults: int
    children: int
    currency_code: str
    subtotal_amount: str
    discount_amount: str
    tax_amount: str
    total_amount: str
    deposit_amount: str
    special_requests: str | None
    management_notes: str | None
    decline_reason: str | None
    hold_expires_at: str | None
    created_at: str
    accommodation_category_name: str | None = None
    accommodation_unit_name: str | None = None


class BookingRequestAction(ApiModel):
    note: str | None = None
    reason: str | None = None
    reference: str | None = None


# ---------- helpers ----------

async def _public_connection(
    request: Request,
    session: AsyncSession,
    x_booking_key: str | None,
) -> Any:
    origin = request.headers.get("origin")
    try:
        return await service.authenticate_website_connection(session, raw_key=x_booking_key or "", origin=origin)
    except service.WebsiteBookingAuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))


async def _property_name(session: AsyncSession, property_id: uuid.UUID) -> str | None:
    prop = await session.get(Property, property_id)
    return prop.name if prop else None


async def _connection_out(session: AsyncSession, row: Any) -> WebsiteConnectionOut:
    return WebsiteConnectionOut(
        id=row.id,
        property_id=row.property_id,
        property_name=await _property_name(session, row.property_id),
        name=row.name,
        website_domain=row.website_domain,
        allowed_origins=row.allowed_origins or [],
        booking_mode=row.booking_mode,
        status=row.status,
        api_key_prefix=row.api_key_prefix,
        config=row.config or {},
        last_used_at=row.last_used_at.isoformat() if row.last_used_at else None,
        created_at=row.created_at.isoformat(),
    )


async def _booking_request_out(session: AsyncSession, row: Any) -> BookingRequestOut:
    prop = await session.get(Property, row.property_id)
    from app.models.pms_reservation import Reservation
    conn = await session.get(WebsiteConnection, row.website_connection_id)
    reservation = await session.get(Reservation, row.reservation_id) if row.reservation_id else None
    category = await session.get(AccommodationCategory, row.accommodation_category_id) if row.accommodation_category_id else None
    unit = await session.get(AccommodationUnit, row.accommodation_unit_id) if row.accommodation_unit_id else None
    return BookingRequestOut(
        id=row.id,
        property_id=row.property_id,
        property_name=prop.name if prop else None,
        website_connection_id=row.website_connection_id,
        website_connection_name=conn.name if conn else None,
        reservation_id=row.reservation_id,
        reservation_code=reservation.code if reservation else None,
        request_status=row.request_status,
        payment_status=row.payment_status,
        source=row.source,
        booking_mode=row.booking_mode,
        guest_first_name=row.guest_first_name,
        guest_last_name=row.guest_last_name,
        guest_email=row.guest_email,
        guest_phone=row.guest_phone,
        guest_country=row.guest_country,
        check_in_date=row.check_in_date,
        check_out_date=row.check_out_date,
        adults=row.adults,
        children=row.children,
        currency_code=row.currency_code,
        subtotal_amount=str(row.subtotal_amount),
        discount_amount=str(row.discount_amount),
        tax_amount=str(row.tax_amount),
        total_amount=str(row.total_amount),
        deposit_amount=str(row.deposit_amount),
        special_requests=row.special_requests,
        management_notes=row.management_notes,
        decline_reason=row.decline_reason,
        hold_expires_at=row.hold_expires_at.isoformat() if row.hold_expires_at else None,
        created_at=row.created_at.isoformat(),
        accommodation_category_name=category.name if category else None,
        accommodation_unit_name=(unit.name or unit.code) if unit else None,
    )


# ---------- admin: website connections ----------

@admin_router.get("/website-connections")
async def list_website_connections(
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.website_connection.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    property_id: uuid.UUID | None = None,
) -> list[dict]:
    rows = await service.list_website_connections(session, property_id=property_id)
    return [(await _connection_out(session, r)).model_dump() for r in rows]


@admin_router.post("/website-connections", status_code=status.HTTP_201_CREATED)
async def create_website_connection(
    payload: WebsiteConnectionCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.website_connection.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row, raw_key = await service.create_website_connection(
            session,
            tenant_id=principal.tenant_id,
            property_id=payload.property_id,
            name=payload.name,
            created_by=principal.user_id,
            website_domain=payload.website_domain,
            allowed_origins=payload.allowed_origins,
            booking_mode=payload.booking_mode,
            config=payload.config,
        )
    except service.WebsiteBookingError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Could not create website connection")
    out = await _connection_out(session, row)
    data = out.model_dump()
    data["api_key"] = raw_key
    return data


@admin_router.patch("/website-connections/{connection_id}")
async def update_website_connection(
    connection_id: uuid.UUID,
    payload: WebsiteConnectionUpdate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.website_connection.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.update_website_connection(
            session,
            connection_id=connection_id,
            actor_user_id=principal.user_id,
            **payload.model_dump(exclude_none=True),
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Website connection not found")
    except service.WebsiteBookingError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    return (await _connection_out(session, row)).model_dump()


@admin_router.post("/website-connections/{connection_id}/rotate-key")
async def rotate_website_connection_key(
    connection_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("integrations.website_connection.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row, raw_key = await service.rotate_website_connection_key(session, connection_id=connection_id, actor_user_id=principal.user_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Website connection not found")
    out = await _connection_out(session, row)
    data = out.model_dump()
    data["api_key"] = raw_key
    return data


# ---------- admin: booking requests ----------

@admin_router.get("/booking-requests")
async def list_booking_requests(
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.booking_request.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
    property_id: uuid.UUID | None = None,
    status: str | None = None,
    source: str | None = None,
    limit: int = Query(default=100, ge=1, le=300),
) -> list[dict]:
    rows = await service.list_booking_requests(session, property_id=property_id, status_filter=status, source=source, limit=limit)
    return [(await _booking_request_out(session, r)).model_dump() for r in rows]


@admin_router.get("/booking-requests/{request_id}")
async def get_booking_request(
    request_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.booking_request.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.get_booking_request(session, request_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking request not found")
    return (await _booking_request_out(session, row)).model_dump()


@admin_router.get("/booking-requests/{request_id}/events")
async def list_booking_request_events(
    request_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.booking_request.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    try:
        await service.get_booking_request(session, request_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking request not found")
    rows = await service.list_booking_request_events(session, request_id=request_id)
    return [
        {
            "id": str(r.id),
            "event_type": r.event_type,
            "from_status": r.from_status,
            "to_status": r.to_status,
            "actor_type": r.actor_type,
            "actor_user_id": str(r.actor_user_id) if r.actor_user_id else None,
            "message": r.message,
            "payload": r.payload,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


def _handle_booking_error(exc: Exception) -> HTTPException:
    if isinstance(exc, LookupError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, service.WebsiteBookingConflict):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, service.WebsiteBookingError):
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    if isinstance(exc, IntegrityError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Booking request conflict")
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@admin_router.post("/booking-requests/{request_id}/review")
async def review_booking_request(
    request_id: uuid.UUID,
    payload: BookingRequestAction,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.booking_request.review"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.mark_booking_request_under_review(session, request_id=request_id, actor_user_id=principal.user_id, note=payload.note)
    except Exception as exc:
        raise _handle_booking_error(exc)
    return (await _booking_request_out(session, row)).model_dump()


@admin_router.post("/booking-requests/{request_id}/approve")
async def approve_booking_request(
    request_id: uuid.UUID,
    payload: BookingRequestAction,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.booking_request.review"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.approve_booking_request(session, request_id=request_id, actor_user_id=principal.user_id, note=payload.note)
    except Exception as exc:
        raise _handle_booking_error(exc)
    return (await _booking_request_out(session, row)).model_dump()


@admin_router.post("/booking-requests/{request_id}/confirm")
async def confirm_booking_request(
    request_id: uuid.UUID,
    payload: BookingRequestAction,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.booking_request.review"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.confirm_booking_request(session, request_id=request_id, actor_user_id=principal.user_id, note=payload.note)
    except Exception as exc:
        raise _handle_booking_error(exc)
    return (await _booking_request_out(session, row)).model_dump()


@admin_router.post("/booking-requests/{request_id}/decline")
async def decline_booking_request(
    request_id: uuid.UUID,
    payload: BookingRequestAction,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.booking_request.review"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.decline_booking_request(session, request_id=request_id, actor_user_id=principal.user_id, reason=payload.reason or payload.note)
    except Exception as exc:
        raise _handle_booking_error(exc)
    return (await _booking_request_out(session, row)).model_dump()


@admin_router.post("/booking-requests/{request_id}/deposit-paid")
async def mark_deposit_paid(
    request_id: uuid.UUID,
    payload: BookingRequestAction,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.booking_request.review"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.mark_booking_request_deposit_paid(session, request_id=request_id, actor_user_id=principal.user_id, reference=payload.reference)
    except Exception as exc:
        raise _handle_booking_error(exc)
    return (await _booking_request_out(session, row)).model_dump()


@admin_router.post("/booking-requests/{request_id}/cancel")
async def cancel_booking_request(
    request_id: uuid.UUID,
    payload: BookingRequestAction,
    principal: Annotated[TenantPrincipal, Depends(require_permission("pms.booking_request.review"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.cancel_booking_request(session, request_id=request_id, actor_user_id=principal.user_id, reason=payload.reason or payload.note)
    except Exception as exc:
        raise _handle_booking_error(exc)
    return (await _booking_request_out(session, row)).model_dump()


# ---------- public endpoints ----------

from app.db import get_session_factory
from app.tenant_context import tenant_session
from sqlalchemy import text as sql_text


async def _open_public_connection(raw_key: str | None, origin: str | None):
    info = await service.resolve_connection_by_key(raw_key=raw_key or "")
    if info is None or not info.get("is_active"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive booking connection")
    tenant_id = info["tenant_id"]
    connection_id = info["website_connection_id"]
    return tenant_id, connection_id


@public_router.get("/property")
async def public_property(
    request: Request,
    x_booking_key: str | None = Header(default=None, alias="X-Booking-Key"),
) -> dict:
    tenant_id, connection_id = await _open_public_connection(x_booking_key, request.headers.get("origin"))
    async with tenant_session(tenant_id) as session:
        connection = await session.get(WebsiteConnection, connection_id)
        if connection is None or connection.status != "active":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid booking connection")
        # origin check
        try:
            await service.authenticate_website_connection(session, raw_key=x_booking_key or "", origin=request.headers.get("origin"))
        except service.WebsiteBookingAuthError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
        prop = await session.get(Property, connection.property_id)
        categories = list((await session.execute(select(AccommodationCategory).where(AccommodationCategory.property_id == connection.property_id, AccommodationCategory.status == "active").order_by(AccommodationCategory.name))).scalars().all())
        units = list((await session.execute(select(AccommodationUnit).where(AccommodationUnit.property_id == connection.property_id, AccommodationUnit.status == "active").order_by(AccommodationUnit.code))).scalars().all())
        await session.commit()
        return {
            "property": {"id": str(prop.id), "name": prop.name, "code": prop.code, "timezone": prop.timezone} if prop else None,
            "booking_mode": connection.booking_mode,
            "currency_code": (connection.config or {}).get("currency_code", "LKR"),
            "categories": [{"id": str(c.id), "name": c.name, "category_type": c.category_type, "capacity_adults": c.capacity_adults, "capacity_children": c.capacity_children} for c in categories],
            "units": [{"id": str(u.id), "name": u.name or u.code, "code": u.code, "accommodation_category_id": str(u.accommodation_category_id)} for u in units],
        }


@public_router.post("/availability")
async def public_availability(
    payload: PublicAvailabilityQuery,
    request: Request,
    x_booking_key: str | None = Header(default=None, alias="X-Booking-Key"),
) -> dict:
    tenant_id, connection_id = await _open_public_connection(x_booking_key, request.headers.get("origin"))
    async with tenant_session(tenant_id) as session:
        connection = await session.get(WebsiteConnection, connection_id)
        if connection is None or connection.status != "active":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid booking connection")
        try:
            await service.authenticate_website_connection(session, raw_key=x_booking_key or "", origin=request.headers.get("origin"))
        except service.WebsiteBookingAuthError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
        config = connection.config or {}
        try:
            availability = await service.check_availability(
                session,
                tenant_id=connection.tenant_id,
                property_id=connection.property_id,
                check_in=payload.check_in_date,
                check_out=payload.check_out_date,
                accommodation_category_id=payload.accommodation_category_id,
                accommodation_unit_id=payload.accommodation_unit_id,
                booking_mode_holds_block=bool(config.get("hold_inventory_on_request", False)),
            )
            quote = await service.calculate_quote(
                session,
                tenant_id=connection.tenant_id,
                property_id=connection.property_id,
                check_in=payload.check_in_date,
                check_out=payload.check_out_date,
                adults=payload.adults,
                children=payload.children,
                accommodation_category_id=payload.accommodation_category_id,
                accommodation_unit_id=payload.accommodation_unit_id,
                currency_code=str(config.get("currency_code", "LKR")),
                config=config,
            )
        except service.WebsiteBookingError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
        await session.commit()
        return {"available": availability["available"], "availability": availability, "quote": quote}


@public_router.post("/requests", status_code=status.HTTP_201_CREATED)
async def public_create_booking_request(
    payload: PublicBookingRequestCreate,
    request: Request,
    x_booking_key: str | None = Header(default=None, alias="X-Booking-Key"),
) -> dict:
    tenant_id, connection_id = await _open_public_connection(x_booking_key, request.headers.get("origin"))
    async with tenant_session(tenant_id) as session:
        connection = await session.get(WebsiteConnection, connection_id)
        if connection is None or connection.status != "active":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid booking connection")
        try:
            await service.authenticate_website_connection(session, raw_key=x_booking_key or "", origin=request.headers.get("origin"))
        except service.WebsiteBookingAuthError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
        try:
            req = await service.submit_booking_request(
                session,
                connection=connection,
                payload=payload.model_dump(),
                origin=request.headers.get("origin"),
            )
        except service.WebsiteBookingConflict as exc:
            await session.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        except service.WebsiteBookingError as exc:
            await session.rollback()
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
        except IntegrityError:
            await session.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Could not submit booking request")
        prop = await session.get(Property, connection.property_id)
        await session.commit()
        return PublicBookingResponse(
            request_id=req.id,
            status=req.request_status,
            payment_status=req.payment_status,
            property_name=prop.name if prop else None,
            check_in_date=req.check_in_date,
            check_out_date=req.check_out_date,
            total_amount=str(req.total_amount),
            deposit_amount=str(req.deposit_amount),
            currency_code=req.currency_code,
            message="Reservation request received" if req.request_status != "confirmed" else "Reservation confirmed",
        ).model_dump()


@public_router.get("/requests/{request_id}")
async def public_get_booking_request(
    request_id: uuid.UUID,
    request: Request,
    x_booking_key: str | None = Header(default=None, alias="X-Booking-Key"),
) -> dict:
    tenant_id, connection_id = await _open_public_connection(x_booking_key, request.headers.get("origin"))
    async with tenant_session(tenant_id) as session:
        connection = await session.get(WebsiteConnection, connection_id)
        if connection is None or connection.status != "active":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid booking connection")
        try:
            await service.authenticate_website_connection(session, raw_key=x_booking_key or "", origin=request.headers.get("origin"))
        except service.WebsiteBookingAuthError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
        req = await service.get_booking_request(session, request_id)
        if req.website_connection_id != connection.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking request not found")
        prop = await session.get(Property, req.property_id)
        await session.commit()
        return {
            "request_id": str(req.id),
            "status": req.request_status,
            "payment_status": req.payment_status,
            "property_name": prop.name if prop else None,
            "check_in_date": req.check_in_date.isoformat(),
            "check_out_date": req.check_out_date.isoformat(),
            "total_amount": str(req.total_amount),
            "deposit_amount": str(req.deposit_amount),
            "currency_code": req.currency_code,
            "hold_expires_at": req.hold_expires_at.isoformat() if req.hold_expires_at else None,
        }
