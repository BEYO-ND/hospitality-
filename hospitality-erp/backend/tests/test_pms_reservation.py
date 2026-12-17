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
