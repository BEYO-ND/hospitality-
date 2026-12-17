"""Integration test: laundry master data.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.identity import User
from app.models.inventory import Category, Item, Uom
from app.models.laundry import (
    Job,
    JobEvent,
    JobLine,
    LinenBatch,
    LinenConditionLog,
    LinenConditionTransition,
    LinenException,
    LinenType,
    Provider,
    ProviderPrice,
)
from app.models.organization import Organization, Property
from app.models.procurement import Supplier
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
        session.add(Tenant(id=t1, code=f"lau-one-{suffix}", name="Lau One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"lau-two-{suffix}", name="Lau Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"lau-{suffix}@example.com", display_name="Lau User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            category = Category(tenant_id=t1, code="LINEN", name="Linen", created_by=u1)
            uom = Uom(tenant_id=t1, code="EA", name="Each", dimension="quantity")
            session.add_all([category, uom])
            await session.flush()
            item = Item(tenant_id=t1, category_id=category.id, base_uom_id=uom.id, code="SHEET", name="Sheet", created_by=u1)
            supplier = Supplier(tenant_id=t1, code="SUP", name="Supplier", supplier_type="services", created_by=u1)
            session.add_all([item, supplier])
            await session.flush()
            linen_type = LinenType(tenant_id=t1, inventory_item_id=item.id, code="SHEET", name="Bed Sheet", created_by=u1)
            session.add(linen_type)
            await session.flush()
            batch = LinenBatch(tenant_id=t1, property_id=prop.id, linen_type_id=linen_type.id, batch_number="B1", condition_code="clean", quantity=Decimal("50.0000"))
            provider = Provider(tenant_id=t1, code="PROV", name="Provider", supplier_id=supplier.id, created_by=u1)
            session.add_all([batch, provider])
            await session.flush()
            session.add(
                ProviderPrice(tenant_id=t1, provider_id=provider.id, linen_type_id=linen_type.id, unit_price=Decimal("1.5000"), effective_from=date(2026, 12, 1))
            )
            type_id, provider_id = linen_type.id, provider.id
            batch_id = batch.id
            job = Job(
                tenant_id=t1,
                property_id=prop.id,
                job_number="JOB-1",
                service_mode="internal",
                job_type="wash",
                status="collected",
                created_by=u1,
            )
            session.add(job)
            await session.flush()
            job_line = JobLine(
                tenant_id=t1,
                property_id=prop.id,
                job_id=job.id,
                linen_type_id=type_id,
                linen_batch_id=batch_id,
                condition_code="used",
                quantity=Decimal("10.0000"),
            )
            session.add(job_line)
            await session.flush()
            session.add(
                JobEvent(
                    tenant_id=t1,
                    property_id=prop.id,
                    job_id=job.id,
                    event_type="collected",
                    recorded_by=u1,
                    occurred_at=datetime.now(timezone.utc),
                )
            )
            session.add(
                LinenConditionLog(
                    tenant_id=t1,
                    property_id=prop.id,
                    linen_batch_id=batch_id,
                    job_line_id=job_line.id,
                    from_code="clean",
                    to_code="used",
                    quantity=Decimal("10.0000"),
                    changed_by=u1,
                    changed_at=datetime.now(timezone.utc),
                )
            )
            session.add(
                LinenException(
                    tenant_id=t1,
                    property_id=prop.id,
                    linen_batch_id=batch_id,
                    job_line_id=job_line.id,
                    exception_type="damaged",
                    quantity=Decimal("1.0000"),
                    occurred_at=datetime.now(timezone.utc),
                    created_by=u1,
                )
            )

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(ProviderPrice(tenant_id=t1, provider_id=provider_id, linen_type_id=type_id, unit_price=Decimal("2.0000"), effective_from=date(2026, 12, 1)))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(LinenConditionTransition(from_code="clean", to_code="used"))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(LinenBatch(tenant_id=t1, property_id=prop.id, linen_type_id=type_id, batch_number="B2", condition_code="clean", quantity=Decimal("-1.0000")))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    Job(
                        tenant_id=t1,
                        property_id=prop.id,
                        job_number="JOB-2",
                        service_mode="outsourced",
                        job_type="wash",
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    LinenConditionLog(
                        tenant_id=t1,
                        property_id=prop.id,
                        linen_batch_id=batch_id,
                        from_code="clean",
                        to_code="clean",
                        quantity=Decimal("1.0000"),
                        changed_by=u1,
                        changed_at=datetime.now(timezone.utc),
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            jobs = (await session.execute(text("SELECT count(*) FROM laundry.job"))).scalar_one()
            assert jobs == 1
            logs = (await session.execute(text("SELECT count(*) FROM laundry.linen_condition_log"))).scalar_one()
            assert logs == 1
            exceptions = (await session.execute(text("SELECT count(*) FROM laundry.linen_exception"))).scalar_one()
            assert exceptions == 1

        async with tenant_session(t1) as session:
            states = (await session.execute(text("SELECT count(*) FROM laundry.linen_condition"))).scalar_one()
            assert states == 6
            transitions = (await session.execute(text("SELECT count(*) FROM laundry.linen_condition_transition"))).scalar_one()
            assert transitions == 10
            terminal = (await session.execute(text("SELECT count(*) FROM laundry.linen_condition WHERE is_terminal"))).scalar_one()
            assert terminal == 1

        async with tenant_session(t2) as session:
            providers = (await session.execute(text("SELECT count(*) FROM laundry.provider"))).scalar_one()
            assert providers == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (LinenException, LinenConditionLog, JobEvent, JobLine, Job, ProviderPrice, Provider, LinenBatch, LinenType):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(Supplier).where(Supplier.tenant_id == tenant_id))
                await session.execute(delete(Item).where(Item.tenant_id == tenant_id))
                await session.execute(delete(Uom).where(Uom.tenant_id == tenant_id))
                await session.execute(delete(Category).where(Category.tenant_id == tenant_id))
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


def test_laundry_master_data() -> None:
    asyncio.run(_run())
