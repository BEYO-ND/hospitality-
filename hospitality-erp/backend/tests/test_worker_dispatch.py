"""End-to-end test of the worker dispatch path (outbox -> consumers).

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.models.billing import BillingPeriod, UsageRate, UsageRecord
from app.models.guests import GuestProfile
from app.models.identity import User
from app.models.integrations import OutboxEvent
from app.models.organization import Organization, Property
from app.models.platform import UsageMetric
from app.models.pms import AccommodationCategory, AccommodationUnit
from app.models.pms_reservation import Reservation
from app.models.reporting import OccupancyDaily, ProjectionCheckpoint
from app.models.tenancy import Tenant
from app.services.outbox import emit_event
from app.tenant_context import tenant_session
from app.worker import _dispatch, _dispatch_all


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    tenant_id = uuid.uuid4()
    user_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"wrk-{suffix}", name="Worker", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"wrk-{suffix}@example.com", display_name="Worker User"))
        metric_id = (
            await session.execute(text("SELECT id FROM platform.usage_metric WHERE event_type = 'reservation.confirmed'"))
        ).scalar_one_or_none()
        created_metric = metric_id is None
        if created_metric:
            metric = UsageMetric(code=f"wrk-metric-{suffix}", name="Reservation", event_type="reservation.confirmed", unit="event")
            session.add(metric)
            await session.flush()
            metric_id = metric.id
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
            reservation = Reservation(
                tenant_id=tenant_id,
                property_id=prop.id,
                code="R1",
                guest_profile_id=guest.id,
                accommodation_category_id=category.id,
                accommodation_unit_id=unit.id,
                status_code="checked_in",
                check_in_date=date(2026, 12, 20),
                check_out_date=date(2026, 12, 22),
                base_amount=Decimal("200.0000"),
                total_amount=Decimal("200.0000"),
                created_by=user_id,
            )
            session.add(reservation)
            await session.flush()
            reservation_id, property_id = reservation.id, prop.id
            await session.flush()
            period = BillingPeriod(tenant_id=tenant_id, year=2026, month=12, created_by=user_id)
            session.add(period)
            await session.flush()
            session.add(
                UsageRate(
                    tenant_id=tenant_id,
                    metric_id=metric_id,
                    unit_price_amount=Decimal("3.0000"),
                    effective_from=date(2026, 1, 1),
                    created_by=user_id,
                )
            )
            await emit_event(
                session,
                tenant_id=tenant_id,
                event_type="reservation.confirmed",
                aggregate_type="reservation",
                aggregate_id=reservation.id,
                property_id=prop.id,
                payload={"reservation_id": str(reservation.id)},
            )

        counts = await _dispatch(tenant_id)
        assert counts == {"published": 1, "failed": 0, "dead_lettered": 0}

        async with tenant_session(tenant_id) as session:
            status = (await session.execute(text("SELECT status FROM integrations.outbox_event"))).scalar_one()
            assert status == "published"
            usage = (await session.execute(text("SELECT quantity, unit FROM billing.usage_record"))).one()
            assert usage.quantity == Decimal("1.0000")
            assert usage.unit == "event"
            occupancy = (await session.execute(text("SELECT rooms_occupied FROM reporting.occupancy_daily ORDER BY stay_date"))).scalars().all()
            assert occupancy == [1, 1]
            checkpoint = (await session.execute(text("SELECT processed_count FROM reporting.projection_checkpoint"))).scalar_one()
            assert checkpoint == 1

        async with tenant_session(tenant_id) as session:
            await emit_event(
                session,
                tenant_id=tenant_id,
                event_type="reservation.checked_in",
                aggregate_type="reservation",
                aggregate_id=reservation_id,
                property_id=property_id,
                payload={"reservation_id": str(reservation_id)},
            )
        all_counts = await _dispatch_all()
        assert all_counts["tenants"] >= 1
        assert all_counts["published"] >= 1
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (UsageRecord, UsageRate, BillingPeriod, OutboxEvent, ProjectionCheckpoint, OccupancyDaily, Reservation, GuestProfile, AccommodationUnit, AccommodationCategory, Property):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            if created_metric:
                await session.execute(delete(UsageMetric).where(UsageMetric.id == metric_id))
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


def test_worker_dispatch_end_to_end() -> None:
    asyncio.run(_run())
