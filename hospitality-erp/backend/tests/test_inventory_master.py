"""Integration test: inventory master data.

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
from app.models.inventory import Batch, Category, Item, Location, Uom, UomConversion, Warehouse
from app.models.organization import Organization, Property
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
        session.add(Tenant(id=t1, code=f"inv-one-{suffix}", name="Inv One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"inv-two-{suffix}", name="Inv Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"inv-{suffix}@example.com", display_name="Inv User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            category = Category(tenant_id=t1, code="FOOD", name="Food", created_by=u1)
            uom_kg = Uom(tenant_id=t1, code="KG", name="Kilogram", dimension="weight")
            uom_g = Uom(tenant_id=t1, code="G", name="Gram", dimension="weight")
            session.add_all([category, uom_kg, uom_g])
            await session.flush()
            session.add(
                UomConversion(tenant_id=t1, from_uom_id=uom_kg.id, to_uom_id=uom_g.id, factor=Decimal("1000.000000"), effective_from=date(2026, 12, 1))
            )
            item = Item(tenant_id=t1, category_id=category.id, base_uom_id=uom_kg.id, code="RICE", name="Rice", created_by=u1)
            session.add(item)
            await session.flush()
            warehouse = Warehouse(tenant_id=t1, property_id=prop.id, code="MAIN", name="Main", warehouse_type="main_store", created_by=u1)
            session.add(warehouse)
            await session.flush()
            location = Location(tenant_id=t1, property_id=prop.id, warehouse_id=warehouse.id, code="A1")
            session.add(location)
            await session.flush()
            session.add(Batch(tenant_id=t1, property_id=prop.id, item_id=item.id, batch_number="B1"))
            category_id, kg_id, g_id, warehouse_id, _item_id = category.id, uom_kg.id, uom_g.id, warehouse.id, item.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    UomConversion(tenant_id=t1, from_uom_id=kg_id, to_uom_id=g_id, factor=Decimal("500.000000"), effective_from=date(2026, 12, 1))
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(Item(tenant_id=t1, category_id=category_id, base_uom_id=kg_id, code="RICE", name="Rice duplicate", created_by=u1))
                await session.flush()

        async with tenant_session(t1) as session:
            session.add(
                Item(tenant_id=t1, property_id=prop.id, category_id=category_id, base_uom_id=kg_id, code="RICE", name="Rice property", created_by=u1)
            )

        with pytest.raises(IntegrityError):
            async with tenant_session(t2) as session:
                session.add(Location(tenant_id=t2, property_id=prop.id, warehouse_id=warehouse_id, code="X1"))
                await session.flush()

        async with tenant_session(t1) as session:
            items = (await session.execute(text("SELECT count(*) FROM inventory.item"))).scalar_one()
            assert items == 2
            batches = (await session.execute(text("SELECT count(*) FROM inventory.batch"))).scalar_one()
            assert batches == 1

        async with tenant_session(t2) as session:
            warehouses = (await session.execute(text("SELECT count(*) FROM inventory.warehouse"))).scalar_one()
            assert warehouses == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (Batch, Location, Warehouse, Item, UomConversion, Uom, Category):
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


def test_inventory_master_data() -> None:
    asyncio.run(_run())
