"""PMS reservation services (DB-04, R-13).

Reservation status changes are validated against pms.reservation_status_transition.
Every change appends a reservation_change row and a domain event to the outbox in
the same transaction.
"""
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.pms_reservation import Reservation, ReservationChange, ReservationNightlyRate
from app.services.outbox import emit_event

EVENT_TYPES = {
    "confirmed": "reservation.confirmed",
    "checked_in": "reservation.checked_in",
    "checked_out": "reservation.checked_out",
    "cancelled": "reservation.cancelled",
    "no_show": "reservation.no_show",
}


class ReservationError(Exception):
    """Base class for reservation failures."""


class TransitionNotAllowed(ReservationError):
    pass


class UnitRequired(ReservationError):
    pass


async def _assert_transition(session: AsyncSession, from_code: str, to_code: str) -> None:
    allowed = (
        await session.execute(
            text(
                "SELECT is_allowed FROM pms.reservation_status_transition "
                "WHERE from_code = :from_code AND to_code = :to_code"
            ),
            {"from_code": from_code, "to_code": to_code},
        )
    ).scalar_one_or_none()
    if not allowed:
        raise TransitionNotAllowed(f"{from_code} -> {to_code} is not allowed")


async def create_reservation(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    guest_profile_id: uuid.UUID,
    accommodation_category_id: uuid.UUID,
    check_in_date: date,
    check_out_date: date,
    created_by: uuid.UUID,
    accommodation_unit_id: uuid.UUID | None = None,
    rate_plan_version_id: uuid.UUID | None = None,
    status_code: str = "tentative",
    adults: int = 1,
    children: int = 0,
    source: str = "direct",
    base_amount: Decimal = Decimal("0"),
    discount_amount: Decimal = Decimal("0"),
    tax_rate: Decimal = Decimal("0"),
    tax_amount: Decimal = Decimal("0"),
    code: str | None = None,
    tentative_expires_at: datetime | None = None,
) -> Reservation:
    if status_code != "tentative" and accommodation_unit_id is None:
        raise UnitRequired("A confirmed or checked-in reservation requires a unit")
    if status_code == "tentative" and tentative_expires_at is None:
        tentative_expires_at = datetime.now(timezone.utc) + timedelta(days=1)
    total = base_amount - discount_amount + tax_amount
    reservation = Reservation(
        tenant_id=tenant_id,
        property_id=property_id,
        code=code or f"RSV-{uuid.uuid4().hex[:10].upper()}",
        guest_profile_id=guest_profile_id,
        accommodation_category_id=accommodation_category_id,
        accommodation_unit_id=accommodation_unit_id,
        rate_plan_version_id=rate_plan_version_id,
        status_code=status_code,
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        adults=adults,
        children=children,
        source=source,
        tentative_expires_at=tentative_expires_at,
        base_amount=base_amount,
        discount_amount=discount_amount,
        tax_rate=tax_rate,
        tax_amount=tax_amount,
        total_amount=total,
        created_by=created_by,
    )
    session.add(reservation)
    await session.flush()

    nights = (check_out_date - check_in_date).days
    per_night = (base_amount / nights).quantize(Decimal("0.0001"))
    allocated = Decimal("0")
    for index in range(nights):
        amount = per_night if index < nights - 1 else base_amount - allocated
        allocated += amount
        session.add(
            ReservationNightlyRate(
                tenant_id=tenant_id,
                property_id=property_id,
                reservation_id=reservation.id,
                stay_date=check_in_date + timedelta(days=index),
                base_amount=amount,
                total_amount=amount,
            )
        )
    session.add(
        ReservationChange(
            tenant_id=tenant_id,
            property_id=property_id,
            reservation_id=reservation.id,
            change_type="created",
            to_values={"status": status_code, "check_in_date": str(check_in_date)},
            new_status_code=status_code,
            changed_by=created_by,
            changed_at=datetime.now(timezone.utc),
        )
    )
    await session.flush()
    if status_code == "confirmed":
        await emit_event(
            session,
            tenant_id=tenant_id,
            event_type="reservation.confirmed",
            aggregate_type="reservation",
            aggregate_id=reservation.id,
            property_id=property_id,
            payload={"reservation_id": str(reservation.id), "unit_id": str(accommodation_unit_id) if accommodation_unit_id else None},
        )
    return reservation


async def transition_reservation(
    session: AsyncSession,
    *,
    reservation_id: uuid.UUID,
    to_code: str,
    changed_by: uuid.UUID,
    reason: str | None = None,
) -> Reservation:
    reservation = await session.get(Reservation, reservation_id)
    if reservation is None:
        raise LookupError("Reservation not found")
    await _assert_transition(session, reservation.status_code, to_code)
    if to_code in ("confirmed", "checked_in", "checked_out") and reservation.accommodation_unit_id is None:
        raise UnitRequired("A confirmed or checked-in reservation requires a unit")

    from app.services import guests as guests_service

    folio = None
    if to_code == "checked_out":
        folio = await guests_service.find_open_reservation_folio(session, reservation.id)
        if folio is not None:
            balance = await guests_service.folio_balance(session, folio.id)
            if balance != 0:
                raise guests_service.OutstandingBalance(f"Outstanding folio balance: {balance}")

    now = datetime.now(timezone.utc)
    old_code = reservation.status_code
    reservation.status_code = to_code
    if to_code == "checked_in":
        reservation.checked_in_at = now
    elif to_code == "checked_out":
        reservation.checked_out_at = now
    elif to_code in ("cancelled", "no_show"):
        reservation.cancelled_at = now
        reservation.cancel_reason = reason

    session.add(
        ReservationChange(
            tenant_id=reservation.tenant_id,
            property_id=reservation.property_id,
            reservation_id=reservation.id,
            change_type="cancelled" if to_code in ("cancelled", "no_show") else "status_changed",
            from_values={"status": old_code},
            to_values={"status": to_code},
            old_status_code=old_code,
            new_status_code=to_code,
            reason=reason,
            changed_by=changed_by,
            changed_at=now,
        )
    )
    await session.flush()

    if to_code == "checked_in":
        folio = await guests_service.ensure_reservation_folio(session, reservation=reservation, created_by=changed_by)
        await guests_service.post_room_charge(session, folio=folio, reservation=reservation, created_by=changed_by)
    elif to_code == "checked_out" and folio is not None:
        folio.status = "closed"
        folio.closed_at = now
        await session.flush()

    await emit_event(
        session,
        tenant_id=reservation.tenant_id,
        event_type=EVENT_TYPES[to_code],
        aggregate_type="reservation",
        aggregate_id=reservation.id,
        property_id=reservation.property_id,
        payload={"reservation_id": str(reservation.id), "from": old_code, "to": to_code},
    )
    return reservation
