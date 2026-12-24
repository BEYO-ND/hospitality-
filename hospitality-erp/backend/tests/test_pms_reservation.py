"""Integration test: reservation lifecycle, R-13 overlap exclusion and RLS.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.guests import GuestProfile
from app.models.identity import User
from app.models.organization import Organization, Property
from app.models.pms import AccommodationCategory, AccommodationUnit
from app.models.pms_reservation import Reservation, ReservationChange, ReservationNightlyRate
from app.models.tenancy import Tenant
from app.tenant_context import tenant_session


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def _reservation(tenant_id, property_id, category_id, unit_id, user_id, guest_profile_id, code, status, check_in, check_out, source="direct"):
    return Reservation(
        tenant_id=tenant_id,
        property_id=property_id,
        code=code,
        guest_profile_id=guest_profile_id,
        accommodation_category_id=category_id,
        accommodation_unit_id=unit_id,
        status_code=status,
        check_in_date=check_in,
        check_out_date=check_out,
        source=source,
        tentative_expires_at=datetime.now(timezone.utc) + timedelta(days=1) if status == "tentative" else None,
        base_amount=Decimal("200.0000"),
        total_amount=Decimal("200.0000"),
        created_by=user_id,
    )


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    t1, t2 = uuid.uuid4(), uuid.uuid4()
    u1 = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=t1, code=f"res-one-{suffix}", name="Res One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"res-two-{suffix}", name="Res Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"res-{suffix}@example.com", display_name="Res User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            category = AccommodationCategory(tenant_id=t1, property_id=prop.id, code="DLX", name="Deluxe", category_type="room", created_by=u1)
            session.add(category)
            await session.flush()
            unit = AccommodationUnit(tenant_id=t1, property_id=prop.id, accommodation_category_id=category.id, code="101", created_by=u1)
            session.add(unit)
            await session.flush()
            guest = GuestProfile(tenant_id=t1, guest_type="individual", first_name="Test", last_name="Guest", created_by=u1)
            session.add(guest)
            await session.flush()
            property_id, category_id, unit_id = prop.id, category.id, unit.id
            guest_id = guest.id
            session.add(
                _reservation(t1, property_id, category_id, unit_id, u1, guest_id, "R1", "confirmed", date(2026, 12, 10), date(2026, 12, 12))
            )

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    _reservation(t1, property_id, category_id, unit_id, u1, guest_id, "R2", "confirmed", date(2026, 12, 11), date(2026, 12, 13))
                )
                await session.flush()

        async with tenant_session(t1) as session:
            session.add(
                _reservation(t1, property_id, category_id, unit_id, u1, guest_id, "R3", "tentative", date(2026, 12, 11), date(2026, 12, 13))
            )

        async with tenant_session(t1) as session:
            codes = (await session.execute(text("SELECT code FROM pms.reservation ORDER BY code"))).scalars().all()
            assert codes == ["R1", "R3"]
            allowed = (
                await session.execute(
                    text(
                        "SELECT is_allowed FROM pms.reservation_status_transition WHERE from_code = 'confirmed' AND to_code = 'checked_in'"
                    )
                )
            ).scalar_one()
            assert allowed is True
            terminal_has_exit = (
                await session.execute(
                    text("SELECT count(*) FROM pms.reservation_status_transition WHERE from_code IN ('checked_out','cancelled','no_show')")
                )
            ).scalar_one()
            assert terminal_has_exit == 0
            res1 = (await session.execute(text("SELECT id, property_id FROM pms.reservation WHERE code = 'R1'"))).one()
            session.add(
                ReservationNightlyRate(
                    tenant_id=t1,
                    property_id=res1.property_id,
                    reservation_id=res1.id,
                    stay_date=date(2026, 12, 10),
                    base_amount=Decimal("200.0000"),
                    total_amount=Decimal("200.0000"),
                )
            )

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                res1 = (await session.execute(text("SELECT id, property_id FROM pms.reservation WHERE code = 'R1'"))).one()
                session.add(
                    ReservationNightlyRate(
                        tenant_id=t1,
                        property_id=res1.property_id,
                        reservation_id=res1.id,
                        stay_date=date(2026, 12, 10),
                        base_amount=Decimal("1.0000"),
                        total_amount=Decimal("1.0000"),
                    )
                )
                await session.flush()

        async with tenant_session(t2) as session:
            count = (await session.execute(text("SELECT count(*) FROM pms.reservation"))).scalar_one()
            assert count == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (ReservationChange, ReservationNightlyRate, Reservation):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(GuestProfile).where(GuestProfile.tenant_id == tenant_id))
                await session.execute(delete(AccommodationUnit).where(AccommodationUnit.tenant_id == tenant_id))
                await session.execute(delete(AccommodationCategory).where(AccommodationCategory.tenant_id == tenant_id))
                await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
                await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(User).where(User.id == u1))
            await session.execute(delete(Tenant).where(Tenant.id.in_([t1, t2])))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_reservation_overlap_and_lifecycle() -> None:
    asyncio.run(_run())


async def _checkout_housekeeping_scenario() -> None:
    from app.models.operations import HousekeepingSchedule, HousekeepingTask, HousekeepingTaskType, RoomStatus
    from app.services import pms as pms_service

    suffix = uuid.uuid4().hex[:8]
    tenant_id = uuid.uuid4()
    user_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"cohk-{suffix}", name="Checkout HK", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"cohk-{suffix}@example.com", display_name="Checkout HK"))
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            org = Organization(tenant_id=tenant_id, code="org", name="Org", organization_type="operating", created_by=user_id)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=tenant_id, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=user_id)
            session.add(prop)
            await session.flush()
            category = AccommodationCategory(tenant_id=tenant_id, property_id=prop.id, code="DLX", name="Deluxe", category_type="room", created_by=user_id)
            session.add(category)
            await session.flush()
            unit = AccommodationUnit(tenant_id=tenant_id, property_id=prop.id, accommodation_category_id=category.id, code="101", created_by=user_id)
            session.add(unit)
            await session.flush()
            guest = GuestProfile(tenant_id=tenant_id, guest_type="individual", first_name="Test", last_name="Guest", created_by=user_id)
            session.add(guest)
            await session.flush()
            task_type = HousekeepingTaskType(tenant_id=tenant_id, code="CHKOUT", name="Checkout clean", created_by=user_id)
            session.add(task_type)
            await session.flush()
            session.add(
                RoomStatus(
                    tenant_id=tenant_id,
                    property_id=prop.id,
                    accommodation_unit_id=unit.id,
                    status_code="clean",
                    status_changed_at=datetime.now(timezone.utc),
                    source="housekeeping",
                    created_by=user_id,
                )
            )
            session.add(
                HousekeepingSchedule(
                    tenant_id=tenant_id,
                    property_id=prop.id,
                    accommodation_unit_id=unit.id,
                    task_type_id=task_type.id,
                    schedule_number=f"S-{suffix}",
                    recurrence_rule="on_checkout",
                    effective_from=date(2026, 1, 1),
                    status="active",
                    created_by=user_id,
                )
            )
            reservation = Reservation(
                tenant_id=tenant_id,
                property_id=prop.id,
                code=f"RCO-{suffix}",
                guest_profile_id=guest.id,
                accommodation_category_id=category.id,
                accommodation_unit_id=unit.id,
                status_code="checked_in",
                check_in_date=date(2026, 12, 10),
                check_out_date=date(2026, 12, 12),
                source="direct",
                base_amount=Decimal("200.0000"),
                total_amount=Decimal("200.0000"),
                created_by=user_id,
                checked_in_at=datetime.now(timezone.utc),
            )
            session.add(reservation)
            await session.flush()
            reservation_id = reservation.id
            unit_id = unit.id
            task_type_id = task_type.id

        async with tenant_session(tenant_id) as session:
            await pms_service.transition_reservation(
                session,
                reservation_id=reservation_id,
                to_code="checked_out",
                changed_by=user_id,
            )

        async with tenant_session(tenant_id) as session:
            room = (
                await session.execute(
                    text("SELECT status_code FROM operations.room_status WHERE tenant_id = :t AND accommodation_unit_id = :u"),
                    {"t": tenant_id, "u": unit_id},
                )
            ).scalar_one()
            assert room == "dirty"
            task = (
                await session.execute(
                    text(
                        "SELECT source, source_id, task_type_id, status FROM operations.housekeeping_task "
                        "WHERE tenant_id = :t AND accommodation_unit_id = :u"
                    ),
                    {"t": tenant_id, "u": unit_id},
                )
            ).one()
            assert task.source == "checkout"
            assert str(task.source_id) == str(reservation_id)
            assert str(task.task_type_id) == str(task_type_id)
            assert task.status == "pending"
    finally:
        from app.models.integrations import OutboxEvent
        from app.models.operations import (
            HousekeepingSchedule,
            HousekeepingTask,
            HousekeepingTaskType,
            RoomStatus,
            RoomStatusLog,
        )
        for tid in (tenant_id,):
            async with tenant_session(tid) as session:
                await session.execute(delete(OutboxEvent).where(OutboxEvent.tenant_id == tid))
                await session.execute(delete(HousekeepingTask).where(HousekeepingTask.tenant_id == tid))
                await session.execute(delete(HousekeepingSchedule).where(HousekeepingSchedule.tenant_id == tid))
                await session.execute(delete(RoomStatusLog).where(RoomStatusLog.tenant_id == tid))
                await session.execute(delete(RoomStatus).where(RoomStatus.tenant_id == tid))
                await session.execute(delete(HousekeepingTaskType).where(HousekeepingTaskType.tenant_id == tid))
                await session.execute(delete(ReservationChange).where(ReservationChange.tenant_id == tid))
                await session.execute(delete(ReservationNightlyRate).where(ReservationNightlyRate.tenant_id == tid))
                await session.execute(delete(Reservation).where(Reservation.tenant_id == tid))
                await session.execute(delete(GuestProfile).where(GuestProfile.tenant_id == tid))
                await session.execute(delete(AccommodationUnit).where(AccommodationUnit.tenant_id == tid))
                await session.execute(delete(AccommodationCategory).where(AccommodationCategory.tenant_id == tid))
                await session.execute(delete(Property).where(Property.tenant_id == tid))
                await session.execute(delete(Organization).where(Organization.tenant_id == tid))
        async with get_session_factory()() as session:
            await session.execute(delete(User).where(User.id == user_id))
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


def test_checkout_marks_room_dirty_and_creates_checkout_task() -> None:
    async def _run_checkout() -> None:
        try:
            if not await _db_available():
                pytest.skip("PostgreSQL is not reachable")
            await _checkout_housekeeping_scenario()
        finally:
            await get_engine().dispose()
    asyncio.run(_run_checkout())
