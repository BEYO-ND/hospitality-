"""PMS reservation services (DB-04, R-13).

Reservation status changes are validated against pms.reservation_status_transition.
Every change appends a reservation_change row and a domain event to the outbox in
the same transaction.
"""
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.operations import HousekeepingTask
from app.models.pms import AccommodationCategory, AccommodationUnit, Rate, RatePlan, RatePlanVersion
from app.models.pms_reservation import AvailabilityBlock, Reservation, ReservationChange, ReservationNightlyRate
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


async def _write_nightly_rates(session: AsyncSession, reservation: Reservation) -> None:
    nights = (reservation.check_out_date - reservation.check_in_date).days
    per_night = (reservation.base_amount / nights).quantize(Decimal("0.0001"))
    allocated = Decimal("0")
    for index in range(nights):
        amount = per_night if index < nights - 1 else reservation.base_amount - allocated
        allocated += amount
        session.add(
            ReservationNightlyRate(
                tenant_id=reservation.tenant_id,
                property_id=reservation.property_id,
                reservation_id=reservation.id,
                stay_date=reservation.check_in_date + timedelta(days=index),
                base_amount=amount,
                total_amount=amount,
            )
        )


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
    if status_code != "tentative" and accommodation_unit_id is not None:
        await _assert_no_availability_block(
            session, tenant_id=tenant_id, unit_id=accommodation_unit_id, check_in=check_in_date, check_out=check_out_date
        )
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

    await _write_nightly_rates(session, reservation)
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
        try:
            from app.services.channel_connectors import enqueue_availability_sync_for_reservation
            await enqueue_availability_sync_for_reservation(
                session,
                tenant_id=tenant_id,
                property_id=property_id,
                reservation_id=reservation.id,
                reason="reservation.confirmed",
            )
        except Exception:
            pass
    return reservation


async def _apply_checkout_housekeeping(
    session: AsyncSession,
    *,
    reservation: Reservation,
    changed_by: uuid.UUID,
    occurred_at: datetime,
) -> None:
    """Best-effort operational side effects for checkout.

    - Marks the room dirty when a room-status row exists (idempotent if already dirty).
    - Creates cleaning task(s) from active checkout schedules when configured.
    This is intentionally config-driven (no hardcoded task type IDs).
    """
    if reservation.accommodation_unit_id is None:
        return

    from app.models.operations import HousekeepingSchedule, RoomStatus
    from app.services.operations import RoomStatusError, create_task, update_room_status

    room_status = (
        await session.execute(
            select(RoomStatus).where(
                RoomStatus.tenant_id == reservation.tenant_id,
                RoomStatus.property_id == reservation.property_id,
                RoomStatus.accommodation_unit_id == reservation.accommodation_unit_id,
            )
        )
    ).scalars().first()
    if room_status is not None and room_status.status_code != "dirty":
        try:
            await update_room_status(
                session,
                tenant_id=reservation.tenant_id,
                property_id=reservation.property_id,
                accommodation_unit_id=reservation.accommodation_unit_id,
                to_code="dirty",
                changed_by=changed_by,
                source="pms",
                reason="Reservation checked out",
            )
        except RoomStatusError:
            # Status may have changed concurrently; checkout should not fail after folio closure.
            pass

    schedules = (
        await session.execute(
            select(HousekeepingSchedule).where(
                HousekeepingSchedule.tenant_id == reservation.tenant_id,
                HousekeepingSchedule.property_id == reservation.property_id,
                HousekeepingSchedule.recurrence_rule == "on_checkout",
                HousekeepingSchedule.status == "active",
                HousekeepingSchedule.effective_from <= occurred_at.date(),
                (
                    (HousekeepingSchedule.effective_to.is_(None))
                    | (HousekeepingSchedule.effective_to >= occurred_at.date())
                ),
            )
        )
    ).scalars().all()

    for schedule in schedules:
        if schedule.accommodation_unit_id and schedule.accommodation_unit_id != reservation.accommodation_unit_id:
            continue
        if (
            schedule.accommodation_category_id
            and schedule.accommodation_category_id != reservation.accommodation_category_id
        ):
            continue
        existing = (
            await session.execute(
                select(HousekeepingTask.id).where(
                    HousekeepingTask.tenant_id == reservation.tenant_id,
                    HousekeepingTask.property_id == reservation.property_id,
                    HousekeepingTask.accommodation_unit_id == reservation.accommodation_unit_id,
                    HousekeepingTask.source == "checkout",
                    HousekeepingTask.source_id == reservation.id,
                    HousekeepingTask.task_type_id == schedule.task_type_id,
                    HousekeepingTask.status.in_(["pending", "assigned", "in_progress"]),
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            continue
        await create_task(
            session,
            tenant_id=reservation.tenant_id,
            property_id=reservation.property_id,
            accommodation_unit_id=reservation.accommodation_unit_id,
            task_type_id=schedule.task_type_id,
            created_by=changed_by,
            source="checkout",
            source_id=reservation.id,
        )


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
    if to_code in ("confirmed", "checked_in") and reservation.accommodation_unit_id is not None:
        await _assert_no_availability_block(
            session,
            tenant_id=reservation.tenant_id,
            unit_id=reservation.accommodation_unit_id,
            check_in=reservation.check_in_date,
            check_out=reservation.check_out_date,
        )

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
    elif to_code == "checked_out":
        if folio is not None:
            folio.status = "closed"
            folio.closed_at = now
            await session.flush()
        await _apply_checkout_housekeeping(
            session,
            reservation=reservation,
            changed_by=changed_by,
            occurred_at=now,
        )

    await emit_event(
        session,
        tenant_id=reservation.tenant_id,
        event_type=EVENT_TYPES[to_code],
        aggregate_type="reservation",
        aggregate_id=reservation.id,
        property_id=reservation.property_id,
        payload={"reservation_id": str(reservation.id), "from": old_code, "to": to_code},
    )
    if to_code in ("confirmed", "checked_in", "checked_out", "cancelled", "no_show"):
        try:
            from app.services.channel_connectors import enqueue_availability_sync_for_reservation
            await enqueue_availability_sync_for_reservation(
                session,
                tenant_id=reservation.tenant_id,
                property_id=reservation.property_id,
                reservation_id=reservation.id,
                reason=f"reservation.{to_code}",
            )
        except Exception:
            # Channel sync enqueue must not break core reservation flow.
            pass
    return reservation


async def update_reservation(
    session: AsyncSession,
    *,
    reservation_id: uuid.UUID,
    changed_by: uuid.UUID,
    check_in_date: date | None = None,
    check_out_date: date | None = None,
    accommodation_unit_id: uuid.UUID | None = None,
    adults: int | None = None,
    children: int | None = None,
) -> Reservation:
    """Update dates/unit/occupancy with re-pricing, overlap re-check and history."""
    reservation = await session.get(Reservation, reservation_id)
    if reservation is None:
        raise LookupError("Reservation not found")
    if reservation.status_code in ("checked_out", "cancelled", "no_show"):
        raise ReservationError("A terminal reservation cannot be changed")

    from_values = {
        "check_in_date": str(reservation.check_in_date),
        "check_out_date": str(reservation.check_out_date),
        "unit_id": str(reservation.accommodation_unit_id) if reservation.accommodation_unit_id else None,
        "adults": reservation.adults,
        "children": reservation.children,
    }
    now = datetime.now(timezone.utc)

    new_in = check_in_date or reservation.check_in_date
    new_out = check_out_date or reservation.check_out_date
    if new_out <= new_in:
        raise ReservationError("check_out_date must be after check_in_date")
    if (new_in, new_out) != (reservation.check_in_date, reservation.check_out_date):
        if reservation.status_code == "checked_in":
            raise ReservationError("Dates cannot change after check-in")
        old_in, old_out = reservation.check_in_date, reservation.check_out_date
        reservation.check_in_date = new_in
        reservation.check_out_date = new_out
        await session.execute(
            text("DELETE FROM pms.reservation_nightly_rate WHERE reservation_id = :id"), {"id": reservation.id}
        )
        await _write_nightly_rates(session, reservation)
        session.add(
            ReservationChange(
                tenant_id=reservation.tenant_id,
                property_id=reservation.property_id,
                reservation_id=reservation.id,
                change_type="dates_changed",
                from_values=from_values,
                to_values={"check_in_date": str(new_in), "check_out_date": str(new_out)},
                changed_by=changed_by,
                changed_at=now,
            )
        )
        await emit_event(
            session,
            tenant_id=reservation.tenant_id,
            event_type="reservation.dates_changed",
            aggregate_type="reservation",
            aggregate_id=reservation.id,
            property_id=reservation.property_id,
            payload={
                "reservation_id": str(reservation.id),
                "old_check_in_date": str(old_in),
                "old_check_out_date": str(old_out),
                "check_in_date": str(new_in),
                "check_out_date": str(new_out),
            },
        )

    if accommodation_unit_id is not None and accommodation_unit_id != reservation.accommodation_unit_id:
        reservation.accommodation_unit_id = accommodation_unit_id
        session.add(
            ReservationChange(
                tenant_id=reservation.tenant_id,
                property_id=reservation.property_id,
                reservation_id=reservation.id,
                change_type="unit_changed",
                from_values=from_values,
                to_values={"unit_id": str(accommodation_unit_id)},
                changed_by=changed_by,
                changed_at=now,
            )
        )
        await emit_event(
            session,
            tenant_id=reservation.tenant_id,
            event_type="reservation.unit_changed",
            aggregate_type="reservation",
            aggregate_id=reservation.id,
            property_id=reservation.property_id,
            payload={"reservation_id": str(reservation.id), "unit_id": str(accommodation_unit_id)},
        )

    if reservation.status_code in ("confirmed", "checked_in") and reservation.accommodation_unit_id is not None:
        await _assert_no_availability_block(
            session,
            tenant_id=reservation.tenant_id,
            unit_id=reservation.accommodation_unit_id,
            check_in=reservation.check_in_date,
            check_out=reservation.check_out_date,
        )

    if adults is not None or children is not None:
        new_adults = adults if adults is not None else reservation.adults
        new_children = children if children is not None else reservation.children
        if new_adults < 1 or new_children < 0:
            raise ReservationError("adults must be at least 1 and children cannot be negative")
        reservation.adults = new_adults
        reservation.children = new_children

    await session.flush()
    return reservation


async def create_rate_plan(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    code: str,
    name: str,
    created_by: uuid.UUID,
    description: str | None = None,
) -> RatePlan:
    plan = RatePlan(
        tenant_id=tenant_id,
        property_id=property_id,
        code=code,
        name=name,
        description=description,
        created_by=created_by,
    )
    session.add(plan)
    await session.flush()
    return plan


async def create_rate_plan_version(
    session: AsyncSession,
    *,
    rate_plan_id: uuid.UUID,
    effective_from: date,
    created_by: uuid.UUID,
    effective_to: date | None = None,
    status_value: str = "draft",
    cancellation_policy: dict | None = None,
) -> RatePlanVersion:
    plan = await session.get(RatePlan, rate_plan_id)
    if plan is None:
        raise LookupError("Rate plan not found")
    if effective_to is not None and effective_to < effective_from:
        raise ReservationError("effective_to must not be before effective_from")
    if status_value == "active":
        overlap = (
            await session.execute(
                text(
                    "SELECT 1 FROM pms.rate_plan_version "
                    "WHERE tenant_id = :tenant_id AND rate_plan_id = :plan_id AND status = 'active' "
                    "AND daterange(effective_from, COALESCE(effective_to, 'infinity'::date), '[]') "
                    "&& daterange(:effective_from, COALESCE(:effective_to, 'infinity'::date), '[]')"
                ),
                {
                    "tenant_id": plan.tenant_id,
                    "plan_id": plan.id,
                    "effective_from": effective_from,
                    "effective_to": effective_to,
                },
            )
        ).first()
        if overlap is not None:
            raise ReservationError("An active version overlaps this effective range")
    next_no = (
        await session.execute(
            text("SELECT COALESCE(MAX(version_no), 0) + 1 FROM pms.rate_plan_version WHERE rate_plan_id = :id"),
            {"id": plan.id},
        )
    ).scalar_one()
    version = RatePlanVersion(
        tenant_id=plan.tenant_id,
        property_id=plan.property_id,
        rate_plan_id=plan.id,
        version_no=next_no,
        effective_from=effective_from,
        effective_to=effective_to,
        status=status_value,
        cancellation_policy=cancellation_policy,
        created_by=created_by,
    )
    session.add(version)
    await session.flush()
    return version


async def create_rate(
    session: AsyncSession,
    *,
    rate_plan_version_id: uuid.UUID,
    accommodation_category_id: uuid.UUID,
    amount: Decimal,
    min_stay_nights: int = 1,
    max_stay_nights: int | None = None,
    season_id: uuid.UUID | None = None,
    status_value: str = "active",
) -> Rate:
    version = await session.get(RatePlanVersion, rate_plan_version_id)
    if version is None:
        raise LookupError("Rate plan version not found")
    if amount < 0:
        raise ReservationError("Rate amount cannot be negative")
    if min_stay_nights < 1 or (max_stay_nights is not None and max_stay_nights < min_stay_nights):
        raise ReservationError("Invalid stay-length limits")
    rate = Rate(
        tenant_id=version.tenant_id,
        property_id=version.property_id,
        rate_plan_version_id=version.id,
        accommodation_category_id=accommodation_category_id,
        season_id=season_id,
        amount=amount,
        min_stay_nights=min_stay_nights,
        max_stay_nights=max_stay_nights,
        status=status_value,
    )
    session.add(rate)
    await session.flush()
    return rate


async def quote_rate(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    accommodation_category_id: uuid.UUID,
    check_in: date,
    check_out: date,
) -> Decimal | None:
    """Best matching nightly rate for a stay: season-specific before base, then stay length."""
    nights = (check_out - check_in).days
    if nights <= 0:
        raise ReservationError("check_out must be after check_in")
    row = (
        await session.execute(
            text(
                """
                SELECT r.amount
                FROM pms.rate r
                JOIN pms.rate_plan_version v
                  ON v.id = r.rate_plan_version_id AND v.tenant_id = r.tenant_id
                LEFT JOIN pms.season s
                  ON s.id = r.season_id AND s.tenant_id = r.tenant_id
                WHERE r.tenant_id = :tenant_id
                  AND r.property_id = :property_id
                  AND r.accommodation_category_id = :category_id
                  AND r.status = 'active'
                  AND v.status = 'active'
                  AND v.effective_from <= :check_in
                  AND (v.effective_to IS NULL OR v.effective_to >= :check_out)
                  AND (s.id IS NULL OR (:check_in >= s.start_date AND :check_out <= s.end_date + 1))
                  AND r.min_stay_nights <= :nights
                  AND (r.max_stay_nights IS NULL OR r.max_stay_nights >= :nights)
                ORDER BY (s.id IS NOT NULL) DESC, COALESCE(s.priority, 0) DESC, r.min_stay_nights DESC, r.amount
                LIMIT 1
                """
            ),
            {
                "tenant_id": tenant_id,
                "property_id": property_id,
                "category_id": accommodation_category_id,
                "check_in": check_in,
                "check_out": check_out,
                "nights": nights,
            },
        )
    ).first()
    return Decimal(row[0]) if row is not None else None


async def activate_rate_plan_version(
    session: AsyncSession, *, version_id: uuid.UUID
) -> RatePlanVersion:
    """Activate a draft version, expiring the previous active version when possible."""
    version = await session.get(RatePlanVersion, version_id)
    if version is None:
        raise LookupError("Rate plan version not found")
    if version.status != "draft":
        raise ReservationError("Only a draft version can be activated")

    actives = list(
        (
            await session.execute(
                text(
                    "SELECT id, effective_from, effective_to FROM pms.rate_plan_version "
                    "WHERE tenant_id = :tenant_id AND rate_plan_id = :plan_id AND status = 'active' AND id <> :id "
                    "AND daterange(effective_from, COALESCE(effective_to, 'infinity'::date), '[]') "
                    "&& daterange(:effective_from, COALESCE(:effective_to, 'infinity'::date), '[]')"
                ),
                {
                    "tenant_id": version.tenant_id,
                    "plan_id": version.rate_plan_id,
                    "id": version.id,
                    "effective_from": version.effective_from,
                    "effective_to": version.effective_to,
                },
            )
        ).all()
    )
    for active in actives:
        if active.effective_to is None and active.effective_from < version.effective_from:
            previous = await session.get(RatePlanVersion, active.id)
            previous.effective_to = version.effective_from - timedelta(days=1)
            previous.status = "expired"
        else:
            raise ReservationError("Another active version overlaps this effective range")
    version.status = "active"
    await session.flush()
    return version


async def _assert_no_availability_block(
    session: AsyncSession, *, tenant_id: uuid.UUID, unit_id: uuid.UUID, check_in: date, check_out: date
) -> None:
    blocked = (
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
    if blocked is not None:
        raise ReservationError("Unit is blocked for these dates")


async def create_availability_block(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    accommodation_unit_id: uuid.UUID,
    start_date: date,
    end_date: date,
    reason: str,
    created_by: uuid.UUID,
    notes: str | None = None,
) -> AvailabilityBlock:
    if end_date <= start_date:
        raise ReservationError("end_date must be after start_date")
    if reason not in ("maintenance", "housekeeping", "owner_use", "other"):
        raise ReservationError("Invalid block reason")
    unit = await session.get(AccommodationUnit, accommodation_unit_id)
    if unit is None or unit.property_id != property_id:
        raise LookupError("Accommodation unit not found in property")
    block = AvailabilityBlock(
        tenant_id=tenant_id,
        property_id=property_id,
        accommodation_unit_id=accommodation_unit_id,
        start_date=start_date,
        end_date=end_date,
        reason=reason,
        notes=notes,
        created_by=created_by,
    )
    session.add(block)
    await session.flush()
    return block


async def release_availability_block(session: AsyncSession, *, block_id: uuid.UUID) -> AvailabilityBlock:
    block = await session.get(AvailabilityBlock, block_id)
    if block is None:
        raise LookupError("Availability block not found")
    if block.status == "released":
        raise ReservationError("Block is already released")
    block.status = "released"
    await session.flush()
    return block


async def create_accommodation_category(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    code: str,
    name: str,
    category_type: str,
    created_by: uuid.UUID,
    capacity_adults: int = 1,
    capacity_children: int = 0,
) -> AccommodationCategory:
    row = AccommodationCategory(
        tenant_id=tenant_id,
        property_id=property_id,
        code=code,
        name=name,
        category_type=category_type,
        capacity_adults=capacity_adults,
        capacity_children=capacity_children,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def list_accommodation_categories(
    session: AsyncSession, *, property_id: uuid.UUID | None = None
) -> list[AccommodationCategory]:
    query = select(AccommodationCategory).order_by(AccommodationCategory.code)
    if property_id is not None:
        query = query.where(AccommodationCategory.property_id == property_id)
    return list((await session.execute(query)).scalars().all())


async def create_accommodation_unit(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    accommodation_category_id: uuid.UUID,
    code: str,
    created_by: uuid.UUID,
    name: str | None = None,
    floor: str | None = None,
    building_id: uuid.UUID | None = None,
    floor_id: uuid.UUID | None = None,
    area_sqm: Decimal | None = None,
) -> AccommodationUnit:
    if building_id is not None:
        from app.models.pms_layout import Building
        from fastapi import HTTPException
        b = await session.get(Building, building_id)
        if b is None or b.property_id != property_id:
            raise HTTPException(status_code=400, detail="Building does not belong to this property")
    if floor_id is not None:
        from app.models.pms_layout import Floor
        from fastapi import HTTPException
        f = await session.get(Floor, floor_id)
        if f is None or f.property_id != property_id:
            raise HTTPException(status_code=400, detail="Floor does not belong to this property")
        if building_id and f.building_id != building_id:
            raise HTTPException(status_code=400, detail="Floor does not belong to the selected building")
    row = AccommodationUnit(
        tenant_id=tenant_id,
        property_id=property_id,
        accommodation_category_id=accommodation_category_id,
        code=code,
        name=name,
        floor=floor,
        building_id=building_id,
        floor_id=floor_id,
        area_sqm=area_sqm,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def list_accommodation_units(
    session: AsyncSession, *, property_id: uuid.UUID | None = None
) -> list[AccommodationUnit]:
    query = select(AccommodationUnit).order_by(AccommodationUnit.code)
    if property_id is not None:
        query = query.where(AccommodationUnit.property_id == property_id)
    return list((await session.execute(query)).scalars().all())
