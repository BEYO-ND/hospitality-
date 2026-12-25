"""External website booking engine services.

Covers website connection management, public availability/quote, request intake,
review/approval, and reservation creation/linking.
"""
from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import Select, and_, func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.guests import GuestProfile
from app.models.integrations import WebsiteConnection
from app.models.organization import Property
from app.models.pms import AccommodationCategory, AccommodationUnit
from app.models.pms_booking import BookingRequest, BookingRequestEvent
from app.models.pms_reservation import AvailabilityBlock, Reservation
from app.services import pms as pms_service
from app.services.audit import record_audit
from app.services.outbox import emit_event

from app.db import get_session_factory
from app.tenant_context import tenant_session

REQUEST_STATUSES = {
    "received",
    "under_review",
    "additional_information_required",
    "alternative_proposed",
    "awaiting_guest_acceptance",
    "awaiting_deposit",
    "confirmed",
    "declined",
    "cancelled",
    "expired",
}
TERMINAL_REQUEST_STATUSES = {"confirmed", "declined", "cancelled", "expired"}
ACTIVE_HOLD_STATUSES = {
    "received",
    "under_review",
    "additional_information_required",
    "alternative_proposed",
    "awaiting_guest_acceptance",
    "awaiting_deposit",
}
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "received": {"under_review", "awaiting_deposit", "confirmed", "declined", "cancelled", "expired", "additional_information_required"},
    "under_review": {"additional_information_required", "alternative_proposed", "awaiting_deposit", "confirmed", "declined", "cancelled", "expired"},
    "additional_information_required": {"under_review", "awaiting_deposit", "confirmed", "declined", "cancelled", "expired"},
    "alternative_proposed": {"awaiting_guest_acceptance", "under_review", "declined", "cancelled", "expired"},
    "awaiting_guest_acceptance": {"under_review", "awaiting_deposit", "confirmed", "declined", "cancelled", "expired"},
    "awaiting_deposit": {"confirmed", "declined", "cancelled", "expired", "under_review"},
    "confirmed": {"cancelled"},
    "declined": set(),
    "cancelled": set(),
    "expired": set(),
}


class WebsiteBookingError(Exception):
    pass


class WebsiteBookingConflict(WebsiteBookingError):
    pass


class WebsiteBookingAuthError(WebsiteBookingError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def generate_api_key() -> tuple[str, str, str]:
    raw = "hpbk_" + secrets.token_urlsafe(32)
    return raw, _hash_key(raw), raw[:12]


def _normalize_origin(origin: str | None) -> str | None:
    if not origin:
        return None
    return origin.strip().rstrip("/").lower()


async def create_website_connection(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    name: str,
    created_by: uuid.UUID,
    website_domain: str | None = None,
    allowed_origins: list[str] | None = None,
    booking_mode: str = "request_to_book",
    config: dict[str, Any] | None = None,
) -> tuple[WebsiteConnection, str]:
    prop = await session.get(Property, property_id)
    if prop is None or prop.tenant_id != tenant_id:
        raise WebsiteBookingError("Property not found")
    if booking_mode not in {"request_to_book", "instant_confirmation", "deposit_confirmation"}:
        raise WebsiteBookingError("Invalid booking mode")
    raw, key_hash, prefix = generate_api_key()
    row = WebsiteConnection(
        tenant_id=tenant_id,
        property_id=property_id,
        name=name.strip(),
        website_domain=(website_domain or "").strip() or None,
        allowed_origins=[o for o in (_normalize_origin(o) for o in (allowed_origins or [])) if o],
        booking_mode=booking_mode,
        status="active",
        api_key_hash=key_hash,
        api_key_prefix=prefix,
        config=config or {},
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    await session.execute(
        text(
            """
            INSERT INTO integrations.website_connection_key (api_key_hash, tenant_id, website_connection_id, is_active)
            VALUES (:hash, :tenant_id, :connection_id, true)
            """
        ),
        {"hash": key_hash, "tenant_id": tenant_id, "connection_id": row.id},
    )
    await record_audit(
        session,
        tenant_id=tenant_id,
        actor_id=created_by,
        action_code="website_connection.created",
        resource_type="website_connection",
        resource_id=row.id,
        details={"property_id": str(property_id), "name": row.name, "booking_mode": booking_mode},
    )
    return row, raw


async def list_website_connections(session: AsyncSession, *, property_id: uuid.UUID | None = None) -> list[WebsiteConnection]:
    q = select(WebsiteConnection).order_by(WebsiteConnection.created_at.desc())
    if property_id is not None:
        q = q.where(WebsiteConnection.property_id == property_id)
    return list((await session.execute(q)).scalars().all())


async def get_website_connection(session: AsyncSession, connection_id: uuid.UUID) -> WebsiteConnection:
    row = await session.get(WebsiteConnection, connection_id)
    if row is None:
        raise LookupError("Website connection not found")
    return row


async def update_website_connection(
    session: AsyncSession,
    *,
    connection_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    name: str | None = None,
    website_domain: str | None = None,
    allowed_origins: list[str] | None = None,
    booking_mode: str | None = None,
    status_value: str | None = None,
    config: dict[str, Any] | None = None,
) -> WebsiteConnection:
    row = await get_website_connection(session, connection_id)
    before = {"name": row.name, "booking_mode": row.booking_mode, "status": row.status}
    if name is not None:
        row.name = name.strip()
    if website_domain is not None:
        row.website_domain = website_domain.strip() or None
    if allowed_origins is not None:
        row.allowed_origins = [o for o in (_normalize_origin(o) for o in allowed_origins) if o]
    if booking_mode is not None:
        if booking_mode not in {"request_to_book", "instant_confirmation", "deposit_confirmation"}:
            raise WebsiteBookingError("Invalid booking mode")
        row.booking_mode = booking_mode
    if status_value is not None:
        if status_value not in {"active", "disabled"}:
            raise WebsiteBookingError("Invalid status")
        row.status = status_value
        await session.execute(
            text("UPDATE integrations.website_connection_key SET is_active = :active WHERE tenant_id = :tenant_id AND website_connection_id = :id"),
            {"active": status_value == "active", "tenant_id": row.tenant_id, "id": row.id},
        )
    if config is not None:
        row.config = {**(row.config or {}), **config}
    row.updated_at = _now()
    await session.flush()
    await record_audit(
        session,
        tenant_id=row.tenant_id,
        actor_id=actor_user_id,
        action_code="website_connection.updated",
        resource_type="website_connection",
        resource_id=row.id,
        details={"before": before, "after": {"name": row.name, "booking_mode": row.booking_mode, "status": row.status}},
    )
    return row


async def rotate_website_connection_key(session: AsyncSession, *, connection_id: uuid.UUID, actor_user_id: uuid.UUID) -> tuple[WebsiteConnection, str]:
    row = await get_website_connection(session, connection_id)
    raw, key_hash, prefix = generate_api_key()
    old_hash = row.api_key_hash
    row.api_key_hash = key_hash
    row.api_key_prefix = prefix
    row.updated_at = _now()
    await session.flush()
    await session.execute(
        text("DELETE FROM integrations.website_connection_key WHERE api_key_hash = :old_hash"),
        {"old_hash": old_hash},
    )
    await session.execute(
        text(
            """
            INSERT INTO integrations.website_connection_key (api_key_hash, tenant_id, website_connection_id, is_active)
            VALUES (:hash, :tenant_id, :connection_id, :active)
            """
        ),
        {"hash": key_hash, "tenant_id": row.tenant_id, "connection_id": row.id, "active": row.status == "active"},
    )
    await record_audit(
        session,
        tenant_id=row.tenant_id,
        actor_id=actor_user_id,
        action_code="website_connection.key_rotated",
        resource_type="website_connection",
        resource_id=row.id,
    )
    return row, raw


async def resolve_connection_by_key(*, raw_key: str) -> dict[str, Any] | None:
    if not raw_key:
        return None
    key_hash = _hash_key(raw_key)
    async with get_session_factory()() as session:
        row = (await session.execute(
            text("""
                SELECT tenant_id, website_connection_id, is_active
                FROM integrations.website_connection_key
                WHERE api_key_hash = :hash
            """),
            {"hash": key_hash},
        )).mappings().first()
        if row is None:
            return None
        return {"tenant_id": row["tenant_id"], "website_connection_id": row["website_connection_id"], "is_active": row["is_active"]}


async def authenticate_website_connection(
    session: AsyncSession,
    *,
    raw_key: str,
    origin: str | None,
) -> WebsiteConnection:
    if not raw_key:
        raise WebsiteBookingAuthError("Missing booking key")
    key_hash = _hash_key(raw_key)
    row = (await session.execute(select(WebsiteConnection).where(WebsiteConnection.api_key_hash == key_hash))).scalars().first()
    if row is None or row.status != "active":
        raise WebsiteBookingAuthError("Invalid or inactive booking connection")
    allowed = [_normalize_origin(o) for o in (row.allowed_origins or []) if o]
    norm_origin = _normalize_origin(origin)
    if allowed:
        if not norm_origin or norm_origin not in allowed:
            raise WebsiteBookingAuthError("Origin not allowed")
    row.last_used_at = _now()
    await session.flush()
    return row


def _nights(check_in: date, check_out: date) -> int:
    nights = (check_out - check_in).days
    if nights <= 0:
        raise WebsiteBookingError("check_out_date must be after check_in_date")
    return nights


async def _resolve_public_category(session: AsyncSession, *, tenant_id: uuid.UUID, property_id: uuid.UUID, accommodation_category_id: uuid.UUID | None) -> AccommodationCategory:
    q = select(AccommodationCategory).where(AccommodationCategory.tenant_id == tenant_id, AccommodationCategory.property_id == property_id, AccommodationCategory.status == "active")
    if accommodation_category_id is not None:
        q = q.where(AccommodationCategory.id == accommodation_category_id)
    q = q.order_by(AccommodationCategory.name)
    rows = list((await session.execute(q)).scalars().all())
    if not rows:
        raise WebsiteBookingError("No active accommodation category found for property")
    if accommodation_category_id is None:
        # prefer a villa/whole-property category if present, else first
        for r in rows:
            if (r.category_type or "").lower() in {"villa", "entire_villa", "house", "property"}:
                return r
        return rows[0]
    return rows[0]


async def _resolve_public_unit(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    accommodation_category_id: uuid.UUID,
    accommodation_unit_id: uuid.UUID | None,
) -> AccommodationUnit | None:
    q = select(AccommodationUnit).where(
        AccommodationUnit.tenant_id == tenant_id,
        AccommodationUnit.property_id == property_id,
        AccommodationUnit.accommodation_category_id == accommodation_category_id,
        AccommodationUnit.status == "active",
    )
    if accommodation_unit_id is not None:
        q = q.where(AccommodationUnit.id == accommodation_unit_id)
    q = q.order_by(AccommodationUnit.code)
    rows = list((await session.execute(q)).scalars().all())
    if accommodation_unit_id is not None:
        if not rows:
            raise WebsiteBookingError("Accommodation unit not found")
        return rows[0]
    # If there is exactly one unit (common for whole-villa), auto-select it.
    if len(rows) == 1:
        return rows[0]
    return None


async def _overlapping_confirmed_reservation_exists(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    unit_id: uuid.UUID,
    check_in: date,
    check_out: date,
    exclude_reservation_id: uuid.UUID | None = None,
) -> bool:
    q = text(
        """
        SELECT 1 FROM pms.reservation
        WHERE tenant_id = :tenant_id
          AND accommodation_unit_id = :unit_id
          AND status_code IN ('confirmed','checked_in')
          AND daterange(check_in_date, check_out_date, '[)') && daterange(:check_in, :check_out, '[)')
          AND (CAST(:exclude_id AS uuid) IS NULL OR id <> CAST(:exclude_id AS uuid))
        LIMIT 1
        """
    )
    row = (await session.execute(q, {"tenant_id": tenant_id, "unit_id": unit_id, "check_in": check_in, "check_out": check_out, "exclude_id": exclude_reservation_id})).first()
    return row is not None


async def _overlapping_block_exists(session: AsyncSession, *, tenant_id: uuid.UUID, unit_id: uuid.UUID, check_in: date, check_out: date) -> bool:
    row = (
        await session.execute(
            text(
                """
                SELECT 1 FROM pms.availability_block
                WHERE tenant_id = :tenant_id AND accommodation_unit_id = :unit_id AND status = 'active'
                  AND daterange(start_date, end_date, '[)') && daterange(:check_in, :check_out, '[)')
                LIMIT 1
                """
            ),
            {"tenant_id": tenant_id, "unit_id": unit_id, "check_in": check_in, "check_out": check_out},
        )
    ).first()
    return row is not None


async def _overlapping_active_hold_exists(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    unit_id: uuid.UUID,
    check_in: date,
    check_out: date,
    exclude_request_id: uuid.UUID | None = None,
) -> bool:
    now = _now()
    row = (
        await session.execute(
            text(
                """
                SELECT 1 FROM pms.booking_request
                WHERE tenant_id = :tenant_id
                  AND accommodation_unit_id = :unit_id
                  AND request_status IN ('received','under_review','additional_information_required','alternative_proposed','awaiting_guest_acceptance','awaiting_deposit')
                  AND (hold_expires_at IS NULL OR hold_expires_at > :now)
                  AND daterange(check_in_date, check_out_date, '[)') && daterange(:check_in, :check_out, '[)')
                  AND (CAST(:exclude_id AS uuid) IS NULL OR id <> CAST(:exclude_id AS uuid))
                LIMIT 1
                """
            ),
            {"tenant_id": tenant_id, "unit_id": unit_id, "check_in": check_in, "check_out": check_out, "now": now, "exclude_id": exclude_request_id},
        )
    ).first()
    return row is not None


async def check_availability(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    check_in: date,
    check_out: date,
    accommodation_category_id: uuid.UUID | None = None,
    accommodation_unit_id: uuid.UUID | None = None,
    booking_mode_holds_block: bool = False,
    exclude_request_id: uuid.UUID | None = None,
    exclude_reservation_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    _nights(check_in, check_out)
    category = await _resolve_public_category(session, tenant_id=tenant_id, property_id=property_id, accommodation_category_id=accommodation_category_id)
    units_q = select(AccommodationUnit).where(
        AccommodationUnit.tenant_id == tenant_id,
        AccommodationUnit.property_id == property_id,
        AccommodationUnit.accommodation_category_id == category.id,
        AccommodationUnit.status == "active",
    )
    if accommodation_unit_id is not None:
        units_q = units_q.where(AccommodationUnit.id == accommodation_unit_id)
    units = list((await session.execute(units_q.order_by(AccommodationUnit.code))).scalars().all())
    if not units:
        return {"available": False, "reason": "no_units", "category_id": str(category.id), "available_unit_ids": []}

    available_units: list[AccommodationUnit] = []
    for unit in units:
        if await _overlapping_confirmed_reservation_exists(session, tenant_id=tenant_id, unit_id=unit.id, check_in=check_in, check_out=check_out, exclude_reservation_id=exclude_reservation_id):
            continue
        if await _overlapping_block_exists(session, tenant_id=tenant_id, unit_id=unit.id, check_in=check_in, check_out=check_out):
            continue
        if booking_mode_holds_block and await _overlapping_active_hold_exists(session, tenant_id=tenant_id, unit_id=unit.id, check_in=check_in, check_out=check_out, exclude_request_id=exclude_request_id):
            continue
        available_units.append(unit)
    return {
        "available": len(available_units) > 0,
        "category_id": str(category.id),
        "category_name": category.name,
        "available_unit_ids": [str(u.id) for u in available_units],
        "suggested_unit_id": str(available_units[0].id) if available_units else None,
    }


async def calculate_quote(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    check_in: date,
    check_out: date,
    adults: int,
    children: int,
    accommodation_category_id: uuid.UUID | None = None,
    accommodation_unit_id: uuid.UUID | None = None,
    currency_code: str = "LKR",
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    nights = _nights(check_in, check_out)
    if adults < 1 or children < 0:
        raise WebsiteBookingError("Invalid guest counts")
    category = await _resolve_public_category(session, tenant_id=tenant_id, property_id=property_id, accommodation_category_id=accommodation_category_id)
    unit = await _resolve_public_unit(session, tenant_id=tenant_id, property_id=property_id, accommodation_category_id=category.id, accommodation_unit_id=accommodation_unit_id)

    nightly_amount = await pms_service.quote_rate(
        session,
        tenant_id=tenant_id,
        property_id=property_id,
        accommodation_category_id=category.id,
        check_in=check_in,
        check_out=check_out,
    )
    if nightly_amount is None:
        # Fallback to configured base rate; still server-side.
        fallback = (config or {}).get("base_nightly_rate")
        if fallback is None:
            raise WebsiteBookingError("No active rate found for selected dates")
        nightly_amount = Decimal(str(fallback))

    nightly_rates: list[dict[str, Any]] = []
    subtotal = Decimal("0")
    for i in range(nights):
        stay_date = check_in + timedelta(days=i)
        nightly_rates.append({"date": stay_date.isoformat(), "amount": str(nightly_amount)})
        subtotal += nightly_amount

    discount_amount = Decimal(str((config or {}).get("discount_amount", "0") or "0"))
    tax_rate = Decimal(str((config or {}).get("tax_rate", "0") or "0"))
    taxable = subtotal - discount_amount
    if taxable < 0:
        taxable = Decimal("0")
    tax_amount = (taxable * tax_rate).quantize(Decimal("0.01"))
    total = (taxable + tax_amount).quantize(Decimal("0.01"))

    deposit_type = (config or {}).get("deposit_type", "percent")
    deposit_value = Decimal(str((config or {}).get("deposit_value", "0") or "0"))
    if deposit_type == "fixed":
        deposit_amount = deposit_value
    else:
        deposit_amount = (total * (deposit_value / Decimal("100"))).quantize(Decimal("0.01")) if deposit_value > 0 else Decimal("0")
    if deposit_amount < 0:
        deposit_amount = Decimal("0")
    if deposit_amount > total:
        deposit_amount = total

    return {
        "property_id": str(property_id),
        "accommodation_category_id": str(category.id),
        "accommodation_category_name": category.name,
        "accommodation_unit_id": str(unit.id) if unit else None,
        "accommodation_unit_name": (unit.name or unit.code) if unit else None,
        "check_in_date": check_in.isoformat(),
        "check_out_date": check_out.isoformat(),
        "nights": nights,
        "adults": adults,
        "children": children,
        "currency_code": currency_code,
        "nightly_rates": nightly_rates,
        "subtotal_amount": str(subtotal.quantize(Decimal("0.01"))),
        "discount_amount": str(discount_amount.quantize(Decimal("0.01"))),
        "tax_amount": str(tax_amount),
        "total_amount": str(total),
        "deposit_amount": str(deposit_amount),
        "pricing_snapshot": {
            "currency_code": currency_code,
            "nights": nights,
            "nightly_amount": str(nightly_amount),
            "nightly_rates": nightly_rates,
            "subtotal_amount": str(subtotal.quantize(Decimal("0.01"))),
            "discount_amount": str(discount_amount.quantize(Decimal("0.01"))),
            "tax_rate": str(tax_rate),
            "tax_amount": str(tax_amount),
            "total_amount": str(total),
            "deposit_amount": str(deposit_amount),
            "deposit_type": deposit_type,
            "deposit_value": str(deposit_value),
        },
    }


async def _find_or_create_guest(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    first_name: str,
    last_name: str,
    email: str | None,
    phone: str | None,
    country: str | None,
    created_by: uuid.UUID,
) -> GuestProfile:
    if email:
        existing = (
            await session.execute(
                select(GuestProfile).where(GuestProfile.tenant_id == tenant_id, func.lower(GuestProfile.email) == email.lower()).order_by(GuestProfile.created_at.desc())
            )
        ).scalars().first()
        if existing:
            # light update of missing fields
            if not existing.phone and phone:
                existing.phone = phone
            if country and not (existing.address or {}).get("country"):
                existing.address = {**(existing.address or {}), "country": country}
            return existing
    guest = GuestProfile(
        tenant_id=tenant_id,
        guest_type="individual",
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        email=(email or "").strip() or None,
        phone=(phone or "").strip() or None,
        address={"country": country.strip()} if country and country.strip() else None,
        created_by=created_by,
    )
    session.add(guest)
    await session.flush()
    return guest


def _request_event(
    *,
    request: BookingRequest,
    event_type: str,
    from_status: str | None,
    to_status: str | None,
    actor_type: str,
    actor_user_id: uuid.UUID | None,
    message: str | None = None,
    payload: dict[str, Any] | None = None,
) -> BookingRequestEvent:
    return BookingRequestEvent(
        tenant_id=request.tenant_id,
        booking_request_id=request.id,
        event_type=event_type,
        from_status=from_status,
        to_status=to_status,
        actor_type=actor_type,
        actor_user_id=actor_user_id,
        message=message,
        payload=payload or {},
    )


async def _lock_unit(session: AsyncSession, *, tenant_id: uuid.UUID, unit_id: uuid.UUID) -> None:
    # Serialize booking decisions for the same unit.
    await session.execute(
        text("SELECT id FROM pms.accommodation_unit WHERE tenant_id = :tenant_id AND id = :unit_id FOR UPDATE"),
        {"tenant_id": tenant_id, "unit_id": unit_id},
    )


async def submit_booking_request(
    session: AsyncSession,
    *,
    connection: WebsiteConnection,
    payload: dict[str, Any],
    origin: str | None = None,
) -> BookingRequest:
    if connection.status != "active":
        raise WebsiteBookingError("Booking connection is disabled")

    idempotency_key = (payload.get("idempotency_key") or "").strip() or None
    if idempotency_key:
        existing = (
            await session.execute(
                select(BookingRequest).where(
                    BookingRequest.website_connection_id == connection.id,
                    BookingRequest.idempotency_key == idempotency_key,
                )
            )
        ).scalars().first()
        if existing:
            return existing

    check_in = payload["check_in_date"]
    check_out = payload["check_out_date"]
    adults = int(payload.get("adults", 1))
    children = int(payload.get("children", 0))
    category_id = payload.get("accommodation_category_id")
    requested_unit_id = payload.get("accommodation_unit_id")
    config = connection.config or {}
    holds_block = bool(config.get("hold_inventory_on_request", False))
    booking_mode = connection.booking_mode

    quote = await calculate_quote(
        session,
        tenant_id=connection.tenant_id,
        property_id=connection.property_id,
        check_in=check_in,
        check_out=check_out,
        adults=adults,
        children=children,
        accommodation_category_id=category_id,
        accommodation_unit_id=requested_unit_id,
        currency_code=(payload.get("currency_code") or config.get("currency_code") or "LKR"),
        config=config,
    )

    category_id_resolved = uuid.UUID(quote["accommodation_category_id"])
    unit_id = uuid.UUID(quote["accommodation_unit_id"]) if quote.get("accommodation_unit_id") else None

    # If multiple units exist and none specified, pick an available one.
    if unit_id is None:
        avail = await check_availability(
            session,
            tenant_id=connection.tenant_id,
            property_id=connection.property_id,
            check_in=check_in,
            check_out=check_out,
            accommodation_category_id=category_id_resolved,
            booking_mode_holds_block=holds_block,
        )
        if not avail["available"]:
            raise WebsiteBookingConflict("Selected dates are not available")
        unit_id = uuid.UUID(avail["suggested_unit_id"])
    else:
        await _lock_unit(session, tenant_id=connection.tenant_id, unit_id=unit_id)
        avail = await check_availability(
            session,
            tenant_id=connection.tenant_id,
            property_id=connection.property_id,
            check_in=check_in,
            check_out=check_out,
            accommodation_category_id=category_id_resolved,
            accommodation_unit_id=unit_id,
            booking_mode_holds_block=holds_block,
        )
        if not avail["available"]:
            raise WebsiteBookingConflict("Selected dates are not available")

    guest = await _find_or_create_guest(
        session,
        tenant_id=connection.tenant_id,
        first_name=payload["guest_first_name"],
        last_name=payload["guest_last_name"],
        email=payload.get("guest_email"),
        phone=payload.get("guest_phone"),
        country=payload.get("guest_country"),
        created_by=connection.created_by,
    )

    hold_hours = int(config.get("hold_hours", 24) or 24)
    hold_expires_at = _now() + timedelta(hours=hold_hours) if holds_block or booking_mode == "deposit_confirmation" else None
    deposit_amount = Decimal(quote["deposit_amount"])
    requires_deposit = booking_mode == "deposit_confirmation" or (booking_mode == "request_to_book" and deposit_amount > 0 and bool(config.get("require_deposit_on_approval", False)))
    initial_status = "received"
    payment_status = "not_required"
    if booking_mode == "instant_confirmation":
        initial_status = "confirmed"
        payment_status = "paid" if Decimal(quote["total_amount"]) == 0 else "pending"  # actual capture handled separately
    elif requires_deposit:
        # still starts as received; deposit requested after approval
        payment_status = "not_required"

    req = BookingRequest(
        tenant_id=connection.tenant_id,
        property_id=connection.property_id,
        website_connection_id=connection.id,
        guest_profile_id=guest.id,
        accommodation_category_id=category_id_resolved,
        accommodation_unit_id=unit_id,
        request_status=initial_status,
        payment_status=payment_status,
        source="website",
        booking_mode=booking_mode,
        guest_first_name=payload["guest_first_name"].strip(),
        guest_last_name=payload["guest_last_name"].strip(),
        guest_email=(payload.get("guest_email") or "").strip() or None,
        guest_phone=(payload.get("guest_phone") or "").strip() or None,
        guest_country=(payload.get("guest_country") or "").strip() or None,
        check_in_date=check_in,
        check_out_date=check_out,
        adults=adults,
        children=children,
        currency_code=quote["currency_code"],
        nightly_rates=quote["nightly_rates"],
        subtotal_amount=Decimal(quote["subtotal_amount"]),
        discount_amount=Decimal(quote["discount_amount"]),
        tax_amount=Decimal(quote["tax_amount"]),
        total_amount=Decimal(quote["total_amount"]),
        deposit_amount=deposit_amount,
        pricing_snapshot=quote["pricing_snapshot"],
        special_requests=(payload.get("special_requests") or "").strip() or None,
        idempotency_key=idempotency_key,
        hold_expires_at=hold_expires_at,
        correlation_id=uuid.uuid4(),
    )
    session.add(req)
    await session.flush()
    session.add(_request_event(request=req, event_type="booking_request.received", from_status=None, to_status=initial_status, actor_type="guest", actor_user_id=None, message="Reservation request received from website", payload={"origin": origin, "booking_mode": booking_mode}))
    await session.flush()

    # For instant confirmation, create a real PMS reservation immediately (authoritative).
    if booking_mode == "instant_confirmation":
        await _confirm_request_with_reservation(session, req=req, actor_user_id=None, actor_type="system", reason="Instant confirmation")
    elif holds_block:
        # Create a tentative hold reservation linked to request (non-blocking at DB constraint level but visible/held by app logic).
        await _create_hold_reservation(session, req=req, actor_user_id=connection.created_by)

    await emit_event(
        session,
        tenant_id=req.tenant_id,
        event_type="booking_request.received",
        aggregate_type="booking_request",
        aggregate_id=req.id,
        property_id=req.property_id,
        payload={"booking_request_id": str(req.id), "status": req.request_status, "property_id": str(req.property_id)},
    )
    await record_audit(
        session,
        tenant_id=req.tenant_id,
        actor_id=None,
        action_code="booking_request.received",
        resource_type="booking_request",
        resource_id=req.id,
        details={"status": req.request_status, "property_id": str(req.property_id), "source": "website"},
    )
    return req


async def _create_hold_reservation(session: AsyncSession, *, req: BookingRequest, actor_user_id: uuid.UUID) -> Reservation:
    if req.reservation_id is not None:
        return await session.get(Reservation, req.reservation_id)  # type: ignore[return-value]
    if req.accommodation_unit_id is None:
        raise WebsiteBookingError("A unit is required to create a hold")
    # lock unit for serialization
    await _lock_unit(session, tenant_id=req.tenant_id, unit_id=req.accommodation_unit_id)
    avail = await check_availability(
        session,
        tenant_id=req.tenant_id,
        property_id=req.property_id,
        check_in=req.check_in_date,
        check_out=req.check_out_date,
        accommodation_category_id=req.accommodation_category_id,
        accommodation_unit_id=req.accommodation_unit_id,
        booking_mode_holds_block=True,
        exclude_request_id=req.id,
    )
    if not avail["available"]:
        raise WebsiteBookingConflict("Selected dates are no longer available")
    reservation = await pms_service.create_reservation(
        session,
        tenant_id=req.tenant_id,
        property_id=req.property_id,
        guest_profile_id=req.guest_profile_id,
        accommodation_category_id=req.accommodation_category_id,
        accommodation_unit_id=req.accommodation_unit_id,
        check_in_date=req.check_in_date,
        check_out_date=req.check_out_date,
        created_by=actor_user_id,
        status_code="tentative",
        adults=req.adults,
        children=req.children,
        source="website",
        base_amount=req.subtotal_amount,
        discount_amount=req.discount_amount,
        tax_amount=req.tax_amount,
        tentative_expires_at=req.hold_expires_at,
        code=None,
    )
    req.reservation_id = reservation.id
    session.add(_request_event(request=req, event_type="booking_request.hold_created", from_status=req.request_status, to_status=req.request_status, actor_type="system", actor_user_id=actor_user_id, message="Temporary hold created", payload={"reservation_id": str(reservation.id)}))
    await session.flush()
    return reservation


async def _confirm_request_with_reservation(
    session: AsyncSession,
    *,
    req: BookingRequest,
    actor_user_id: uuid.UUID | None,
    actor_type: str,
    reason: str | None = None,
) -> Reservation:
    if req.accommodation_unit_id is None or req.guest_profile_id is None or req.accommodation_category_id is None:
        raise WebsiteBookingError("Booking request is missing required guest/unit/category data")
    await _lock_unit(session, tenant_id=req.tenant_id, unit_id=req.accommodation_unit_id)
    # Revalidate availability against confirmed/checked_in reservations and active blocks.
    avail = await check_availability(
        session,
        tenant_id=req.tenant_id,
        property_id=req.property_id,
        check_in=req.check_in_date,
        check_out=req.check_out_date,
        accommodation_category_id=req.accommodation_category_id,
        accommodation_unit_id=req.accommodation_unit_id,
        booking_mode_holds_block=False,
        exclude_request_id=req.id,
        exclude_reservation_id=req.reservation_id,
    )
    if not avail["available"]:
        req.request_status = "expired" if req.hold_expires_at and req.hold_expires_at < _now() else req.request_status
        raise WebsiteBookingConflict("Selected dates are no longer available")

    now = _now()
    # If there's an existing linked tentative reservation, confirm it.
    reservation = await session.get(Reservation, req.reservation_id) if req.reservation_id else None
    if reservation is not None:
        # ensure it still matches
        reservation.check_in_date = req.check_in_date
        reservation.check_out_date = req.check_out_date
        reservation.accommodation_unit_id = req.accommodation_unit_id
        reservation.adults = req.adults
        reservation.children = req.children
        reservation.base_amount = req.subtotal_amount
        reservation.discount_amount = req.discount_amount
        reservation.tax_amount = req.tax_amount
        reservation.total_amount = req.total_amount
        reservation.source = "website"
        await session.flush()
        if reservation.status_code == "tentative":
            created_by = actor_user_id or req.reviewed_by
            if created_by is None:
                conn = await session.get(WebsiteConnection, req.website_connection_id)
                created_by = conn.created_by if conn else None
            if created_by is None:
                raise WebsiteBookingError("Cannot confirm reservation without an actor user")
            reservation = await pms_service.transition_reservation(
                session,
                reservation_id=reservation.id,
                to_code="confirmed",
                changed_by=created_by,
                reason=reason or "Website booking confirmed",
            )
        elif reservation.status_code != "confirmed":
            # unexpected state; create a new confirmed reservation
            reservation = None

    if reservation is None:
        # actor_user_id required by pms service; for system/guest use created_by-like fallback is not available.
        # Use the connection creator stored on request context? we don't have it; use reviewed_by or a deterministic system actor.
        # We'll use actor_user_id if present else req.reviewed_by else raise.
        created_by = actor_user_id or req.reviewed_by
        if created_by is None:
            # fallback: use the website connection creator
            conn = await session.get(WebsiteConnection, req.website_connection_id)
            created_by = conn.created_by if conn else None
        if created_by is None:
            raise WebsiteBookingError("Cannot confirm reservation without an actor user")
        reservation = await pms_service.create_reservation(
            session,
            tenant_id=req.tenant_id,
            property_id=req.property_id,
            guest_profile_id=req.guest_profile_id,
            accommodation_category_id=req.accommodation_category_id,
            accommodation_unit_id=req.accommodation_unit_id,
            check_in_date=req.check_in_date,
            check_out_date=req.check_out_date,
            created_by=created_by,
            status_code="confirmed",
            adults=req.adults,
            children=req.children,
            source="website",
            base_amount=req.subtotal_amount,
            discount_amount=req.discount_amount,
            tax_amount=req.tax_amount,
        )

    old = req.request_status
    req.request_status = "confirmed"
    req.reservation_id = reservation.id
    req.confirmed_at = now
    req.reviewed_at = req.reviewed_at or now
    if actor_user_id:
        req.reviewed_by = actor_user_id
    if req.payment_status == "not_required" and req.deposit_amount > 0 and req.booking_mode == "deposit_confirmation":
        req.payment_status = "pending"
    session.add(_request_event(request=req, event_type="booking_request.confirmed", from_status=old, to_status="confirmed", actor_type=actor_type, actor_user_id=actor_user_id, message=reason or "Booking confirmed", payload={"reservation_id": str(reservation.id)}))
    await session.flush()
    await emit_event(
        session,
        tenant_id=req.tenant_id,
        event_type="booking_request.confirmed",
        aggregate_type="booking_request",
        aggregate_id=req.id,
        property_id=req.property_id,
        payload={"booking_request_id": str(req.id), "reservation_id": str(reservation.id)},
    )
    await record_audit(
        session,
        tenant_id=req.tenant_id,
        actor_id=actor_user_id,
        action_code="booking_request.confirmed",
        resource_type="booking_request",
        resource_id=req.id,
        details={"status": "confirmed", "reservation_id": str(reservation.id)},
    )
    return reservation


async def list_booking_requests(
    session: AsyncSession,
    *,
    property_id: uuid.UUID | None = None,
    status_filter: str | None = None,
    source: str | None = None,
    limit: int = 100,
) -> list[BookingRequest]:
    q = select(BookingRequest).order_by(BookingRequest.created_at.desc()).limit(limit)
    if property_id is not None:
        q = q.where(BookingRequest.property_id == property_id)
    if status_filter:
        q = q.where(BookingRequest.request_status == status_filter)
    if source:
        q = q.where(BookingRequest.source == source)
    return list((await session.execute(q)).scalars().all())


async def get_booking_request(session: AsyncSession, request_id: uuid.UUID) -> BookingRequest:
    row = await session.get(BookingRequest, request_id)
    if row is None:
        raise LookupError("Booking request not found")
    return row


def _ensure_transition(req: BookingRequest, to_status: str) -> None:
    allowed = ALLOWED_TRANSITIONS.get(req.request_status, set())
    if to_status not in allowed:
        raise WebsiteBookingError(f"Cannot transition booking request from {req.request_status} to {to_status}")


async def mark_booking_request_under_review(session: AsyncSession, *, request_id: uuid.UUID, actor_user_id: uuid.UUID, note: str | None = None) -> BookingRequest:
    req = await get_booking_request(session, request_id)
    _ensure_transition(req, "under_review")
    old = req.request_status
    req.request_status = "under_review"
    req.reviewed_by = actor_user_id
    req.reviewed_at = _now()
    if note:
        req.management_notes = (req.management_notes + "\n" if req.management_notes else "") + note
    session.add(_request_event(request=req, event_type="booking_request.under_review", from_status=old, to_status="under_review", actor_type="staff", actor_user_id=actor_user_id, message=note))
    await session.flush()
    return req


async def decline_booking_request(session: AsyncSession, *, request_id: uuid.UUID, actor_user_id: uuid.UUID, reason: str | None = None) -> BookingRequest:
    req = await get_booking_request(session, request_id)
    _ensure_transition(req, "declined")
    old = req.request_status
    req.request_status = "declined"
    req.decline_reason = reason
    req.reviewed_by = actor_user_id
    req.reviewed_at = _now()
    # Release linked tentative reservation if any
    if req.reservation_id:
        res = await session.get(Reservation, req.reservation_id)
        if res and res.status_code == "tentative":
            await pms_service.transition_reservation(session, reservation_id=res.id, to_code="cancelled", changed_by=actor_user_id, reason=reason or "Booking request declined")
    session.add(_request_event(request=req, event_type="booking_request.declined", from_status=old, to_status="declined", actor_type="staff", actor_user_id=actor_user_id, message=reason))
    await emit_event(session, tenant_id=req.tenant_id, event_type="booking_request.declined", aggregate_type="booking_request", aggregate_id=req.id, property_id=req.property_id, payload={"booking_request_id": str(req.id), "reason": reason})
    await session.flush()
    return req


async def approve_booking_request(session: AsyncSession, *, request_id: uuid.UUID, actor_user_id: uuid.UUID, note: str | None = None) -> BookingRequest:
    req = await get_booking_request(session, request_id)
    # Decide next state: deposit required -> awaiting_deposit, else confirm now.
    conn = await session.get(WebsiteConnection, req.website_connection_id)
    config = (conn.config if conn else {}) or {}
    requires_deposit = req.booking_mode == "deposit_confirmation" or bool(config.get("require_deposit_on_approval")) or req.deposit_amount > 0 and req.booking_mode != "request_to_book"
    if req.booking_mode == "request_to_book" and not bool(config.get("require_deposit_on_approval")):
        # confirm directly
        await _confirm_request_with_reservation(session, req=req, actor_user_id=actor_user_id, actor_type="staff", reason=note or "Approved by management")
        return req
    # deposit flow
    _ensure_transition(req, "awaiting_deposit")
    old = req.request_status
    req.request_status = "awaiting_deposit"
    req.payment_status = "deposit_requested" if req.deposit_amount > 0 else "pending"
    req.reviewed_by = actor_user_id
    req.reviewed_at = _now()
    if not req.hold_expires_at:
        hold_hours = int(config.get("hold_hours", 24) or 24)
        req.hold_expires_at = _now() + timedelta(hours=hold_hours)
    if note:
        req.management_notes = (req.management_notes + "\n" if req.management_notes else "") + note
    # ensure hold reservation exists if configured/needed
    if req.reservation_id is None:
        await _create_hold_reservation(session, req=req, actor_user_id=actor_user_id)
    session.add(_request_event(request=req, event_type="booking_request.awaiting_deposit", from_status=old, to_status="awaiting_deposit", actor_type="staff", actor_user_id=actor_user_id, message=note))
    await emit_event(session, tenant_id=req.tenant_id, event_type="booking_request.awaiting_deposit", aggregate_type="booking_request", aggregate_id=req.id, property_id=req.property_id, payload={"booking_request_id": str(req.id)})
    await session.flush()
    return req


async def confirm_booking_request(session: AsyncSession, *, request_id: uuid.UUID, actor_user_id: uuid.UUID, note: str | None = None) -> BookingRequest:
    req = await get_booking_request(session, request_id)
    if req.request_status == "confirmed":
        return req
    if req.request_status not in {"received", "under_review", "additional_information_required", "awaiting_guest_acceptance", "awaiting_deposit"}:
        raise WebsiteBookingError(f"Cannot confirm request in status {req.request_status}")
    await _confirm_request_with_reservation(session, req=req, actor_user_id=actor_user_id, actor_type="staff", reason=note or "Confirmed by management")
    return req


async def mark_booking_request_deposit_paid(session: AsyncSession, *, request_id: uuid.UUID, actor_user_id: uuid.UUID, reference: str | None = None) -> BookingRequest:
    req = await get_booking_request(session, request_id)
    if req.request_status not in {"awaiting_deposit", "under_review", "received"}:
        raise WebsiteBookingError(f"Cannot mark deposit paid in status {req.request_status}")
    # If hold expired and availability gone, do NOT auto-confirm; route to reconciliation.
    if req.hold_expires_at and req.hold_expires_at < _now():
        req.payment_status = "reconciliation_required"
        session.add(_request_event(request=req, event_type="booking_request.payment_reconciliation_required", from_status=req.request_status, to_status=req.request_status, actor_type="system", actor_user_id=actor_user_id, message="Payment received after hold expiry; manual reconciliation required", payload={"reference": reference}))
        await session.flush()
        return req
    # revalidate availability before confirming
    if req.accommodation_unit_id:
        await _lock_unit(session, tenant_id=req.tenant_id, unit_id=req.accommodation_unit_id)
        avail = await check_availability(session, tenant_id=req.tenant_id, property_id=req.property_id, check_in=req.check_in_date, check_out=req.check_out_date, accommodation_category_id=req.accommodation_category_id, accommodation_unit_id=req.accommodation_unit_id, booking_mode_holds_block=False, exclude_request_id=req.id, exclude_reservation_id=req.reservation_id)
        if not avail["available"]:
            req.payment_status = "reconciliation_required"
            session.add(_request_event(request=req, event_type="booking_request.payment_reconciliation_required", from_status=req.request_status, to_status=req.request_status, actor_type="system", actor_user_id=actor_user_id, message="Payment received but inventory no longer available; manual reconciliation required", payload={"reference": reference}))
            await session.flush()
            return req
    req.payment_status = "paid"
    await _confirm_request_with_reservation(session, req=req, actor_user_id=actor_user_id, actor_type="staff", reason=f"Deposit verified{f' ({reference})' if reference else ''}")
    return req


async def cancel_booking_request(session: AsyncSession, *, request_id: uuid.UUID, actor_user_id: uuid.UUID, reason: str | None = None) -> BookingRequest:
    req = await get_booking_request(session, request_id)
    if req.request_status in {"cancelled", "declined"}:
        return req
    if req.request_status == "confirmed" and req.reservation_id:
        # cancel reservation too (if allowed)
        res = await session.get(Reservation, req.reservation_id)
        if res and res.status_code in {"confirmed", "tentative"}:
            await pms_service.transition_reservation(session, reservation_id=res.id, to_code="cancelled", changed_by=actor_user_id, reason=reason or "Booking request cancelled")
    old = req.request_status
    # allow cancel from most states
    if "cancelled" not in ALLOWED_TRANSITIONS.get(req.request_status, set()) and req.request_status != "confirmed":
        # allow administrative cancel as fallback
        pass
    req.request_status = "cancelled"
    req.cancelled_at = _now()
    req.reviewed_by = actor_user_id
    req.reviewed_at = _now()
    if req.reservation_id:
        res = await session.get(Reservation, req.reservation_id)
        if res and res.status_code == "tentative":
            await pms_service.transition_reservation(session, reservation_id=res.id, to_code="cancelled", changed_by=actor_user_id, reason=reason or "Booking request cancelled")
    session.add(_request_event(request=req, event_type="booking_request.cancelled", from_status=old, to_status="cancelled", actor_type="staff", actor_user_id=actor_user_id, message=reason))
    await session.flush()
    return req


async def expire_booking_requests(session: AsyncSession, *, tenant_id: uuid.UUID, limit: int = 100) -> int:
    now = _now()
    rows = (
        await session.execute(
            select(BookingRequest)
            .where(
                BookingRequest.tenant_id == tenant_id,
                BookingRequest.request_status.in_(["received", "under_review", "additional_information_required", "awaiting_guest_acceptance", "awaiting_deposit", "alternative_proposed"]),
                BookingRequest.hold_expires_at.is_not(None),
                BookingRequest.hold_expires_at < now,
            )
            .limit(limit)
        )
    ).scalars().all()
    count = 0
    for req in rows:
        old = req.request_status
        req.request_status = "expired"
        if req.reservation_id:
            res = await session.get(Reservation, req.reservation_id)
            if res and res.status_code == "tentative":
                conn = await session.get(WebsiteConnection, req.website_connection_id)
                actor = conn.created_by if conn else None
                if actor:
                    await pms_service.transition_reservation(session, reservation_id=res.id, to_code="cancelled", changed_by=actor, reason="Booking hold expired")
        session.add(_request_event(request=req, event_type="booking_request.expired", from_status=old, to_status="expired", actor_type="system", actor_user_id=None, message="Hold expired"))
        count += 1
    if count:
        await session.flush()
    return count


async def list_booking_request_events(session: AsyncSession, *, request_id: uuid.UUID) -> list[BookingRequestEvent]:
    return list(
        (
            await session.execute(
                select(BookingRequestEvent)
                .where(BookingRequestEvent.booking_request_id == request_id)
                .order_by(BookingRequestEvent.created_at.desc())
            )
        ).scalars().all()
    )
