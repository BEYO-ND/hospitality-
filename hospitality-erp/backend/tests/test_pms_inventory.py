"""Integration test: PMS accommodation inventory and pricing.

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
from app.models.identity import User
from app.models.organization import Organization, Property
from app.models.pms import (
    AccommodationCategory,
    AccommodationUnit,
    AccommodationUnitAttribute,
    Rate,
    RatePlan,
    RatePlanVersion,
    Season,
)
from app.models.tenancy import Tenant
from app.tenant_context import tenant_session


async def _db_available() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    t1, t2 = uuid.uuid4(), uuid.uuid4()
    u1 = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=t1, code=f"pms-one-{suffix}", name="PMS One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"pms-two-{suffix}", name="PMS Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"pms-{suffix}@example.com", display_name="PMS User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            category = AccommodationCategory(
                tenant_id=t1, property_id=prop.id, code="DLX", name="Deluxe", category_type="room", created_by=u1
            )
            session.add(category)
            await session.flush()
            unit = AccommodationUnit(
                tenant_id=t1, property_id=prop.id, accommodation_category_id=category.id, code="101", created_by=u1
            )
            session.add(unit)
            await session.flush()
            session.add(AccommodationUnitAttribute(tenant_id=t1, property_id=prop.id, accommodation_unit_id=unit.id, key="bed_type", value={"type": "king"}))
            plan = RatePlan(tenant_id=t1, property_id=prop.id, code="BAR", name="Best Available", created_by=u1)
            session.add(plan)
            await session.flush()
            version = RatePlanVersion(
                tenant_id=t1, property_id=prop.id, rate_plan_id=plan.id, version_no=1, effective_from=date(2026, 1, 1), created_by=u1
            )
            session.add(version)
            await session.flush()
            season = Season(
                tenant_id=t1,
                property_id=prop.id,
                code="HIGH",
                name="High",
                start_date=date(2026, 7, 1),
                end_date=date(2026, 8, 31),
                created_by=u1,
            )
            session.add(season)
            await session.flush()
            session.add(
                Rate(
                    tenant_id=t1,
                    property_id=prop.id,
                    rate_plan_version_id=version.id,
                    accommodation_category_id=category.id,
                    season_id=season.id,
                    amount=Decimal("150.0000"),
                )
            )
            category_id, _unit_id, _plan_id, version_id, season_id = category.id, unit.id, plan.id, version.id, season.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    AccommodationUnit(tenant_id=t1, property_id=prop.id, accommodation_category_id=category_id, code="101", created_by=u1)
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    Season(
                        tenant_id=t1,
                        property_id=prop.id,
                        code="HIGH",
                        name="High duplicate",
                        start_date=date(2026, 7, 15),
                        end_date=date(2026, 7, 31),
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    Rate(
                        tenant_id=t1,
                        property_id=prop.id,
                        rate_plan_version_id=version_id,
                        accommodation_category_id=category_id,
                        season_id=season_id,
                        amount=Decimal("200.0000"),
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            units = (await session.execute(text("SELECT count(*) FROM pms.accommodation_unit"))).scalar_one()
            assert units == 1
            rates = (await session.execute(text("SELECT amount FROM pms.rate"))).scalar_one()
            assert rates == Decimal("150.0000")

        async with tenant_session(t2) as session:
            categories = (await session.execute(text("SELECT count(*) FROM pms.accommodation_category"))).scalar_one()
            assert categories == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (Rate, Season, RatePlanVersion, RatePlan, AccommodationUnitAttribute, AccommodationUnit, AccommodationCategory):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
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


def test_pms_inventory_and_rates() -> None:
    asyncio.run(_run())
