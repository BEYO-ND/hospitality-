"""Concurrency test: two overlapping confirmed reservations cannot both commit.

The R-13 GiST exclusion constraint must serialize concurrent transactions.
Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.guests import GuestProfile
from app.models.identity import User
from app.models.integrations import OutboxEvent
from app.models.organization import Organization, Property
from app.models.pms import AccommodationCategory, AccommodationUnit
from app.models.pms_reservation import Reservation, ReservationChange, ReservationNightlyRate
from app.models.tenancy import Tenant
from app.services.pms import create_reservation
from app.tenant_context import tenant_session


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _attempt(tenant_id, property_id, category_id, unit_id, guest_id, user_id, code, hold):
    try:
        async with tenant_session(tenant_id) as session:
            await create_reservation(
                session,
                tenant_id=tenant_id,
                property_id=property_id,
                guest_profile_id=guest_id,
                accommodation_category_id=category_id,
                accommodation_unit_id=unit_id,
                status_code="confirmed",
                check_in_date=date(2027, 5, 10),
                check_out_date=date(2027, 5, 12),
                base_amount=Decimal("100.0000"),
                code=code,
                created_by=user_id,
            )
            await asyncio.sleep(hold)
        return "ok"
    except IntegrityError:
        return "conflict"


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    tenant_id = uuid.uuid4()
    user_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"conc-{suffix}", name="Concurrency", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"conc-{suffix}@example.com", display_name="Concurrency User"))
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
            guest = GuestProfile(tenant_id=tenant_id, guest_type="individual", first_name="Ada", last_name="Guest", created_by=user_id)
            session.add_all([unit, guest])
            await session.flush()
            property_id, category_id, unit_id, guest_id = prop.id, category.id, unit.id, guest.id

        results = await asyncio.gather(
            _attempt(tenant_id, property_id, category_id, unit_id, guest_id, user_id, "CONC-1", 0.3),
            _attempt(tenant_id, property_id, category_id, unit_id, guest_id, user_id, "CONC-2", 0.0),
        )
        assert sorted(results) == ["conflict", "ok"], results

        async with tenant_session(tenant_id) as session:
            count = (await session.execute(text("SELECT count(*) FROM pms.reservation"))).scalar_one()
            assert count == 1
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (ReservationChange, ReservationNightlyRate, Reservation, OutboxEvent, GuestProfile):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            for model in (AccommodationUnit, AccommodationCategory, Property):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(User).where(User.id == user_id))
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_concurrent_overlapping_reservations() -> None:
    asyncio.run(_run())
