"""Integration test: inventory ledger.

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
from app.models.inventory import (
    Category,
    CostLayer,
    Item,
    Location,
    StockBalance,
    StockCount,
    StockCountLine,
    StockMovement,
    Uom,
    Warehouse,
)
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


def _movement(tenant_id, property_id, item_id, warehouse_id, location_id, uom_id, user_id, key, movement_type, quantity):
    return StockMovement(
        tenant_id=tenant_id,
        property_id=property_id,
        idempotency_key=key,
        movement_type=movement_type,
        source_module="inventory",
        item_id=item_id,
        warehouse_id=warehouse_id,
        location_id=location_id,
        uom_id=uom_id,
        quantity=quantity,
        unit_cost=Decimal("5.0000"),
        total_cost=quantity * Decimal("5.0000"),
        movement_date=date(2026, 12, 17),
        posted_at=datetime.now(timezone.utc),
        created_by=user_id,
    )


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    t1, t2 = uuid.uuid4(), uuid.uuid4()
    u1 = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=t1, code=f"led-one-{suffix}", name="Led One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"led-two-{suffix}", name="Led Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"led-{suffix}@example.com", display_name="Led User"))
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
            uom = Uom(tenant_id=t1, code="KG", name="Kilogram", dimension="weight")
            session.add_all([category, uom])
            await session.flush()
            item = Item(tenant_id=t1, category_id=category.id, base_uom_id=uom.id, code="RICE", name="Rice", created_by=u1)
            session.add(item)
            await session.flush()
            warehouse = Warehouse(tenant_id=t1, property_id=prop.id, code="MAIN", name="Main", warehouse_type="main_store", created_by=u1)
            session.add(warehouse)
            await session.flush()
            location = Location(tenant_id=t1, property_id=prop.id, warehouse_id=warehouse.id, code="A1")
            session.add(location)
            await session.flush()
            property_id, item_id, warehouse_id, location_id, uom_id, _category_id = (
                prop.id,
                item.id,
                warehouse.id,
                location.id,
                uom.id,
                category.id,
            )

            movement = _movement(t1, property_id, item_id, warehouse_id, location_id, uom_id, u1, "mov-1", "receipt", Decimal("10.0000"))
            session.add(movement)
            await session.flush()
            session.add(
                StockBalance(
                    tenant_id=t1,
                    item_id=item_id,
                    warehouse_id=warehouse_id,
                    location_id=location_id,
                    quantity=Decimal("10.0000"),
                    average_cost=Decimal("5.0000"),
                    last_movement_id=movement.id,
                )
            )
            session.add(
                CostLayer(
                    tenant_id=t1,
                    item_id=item_id,
                    warehouse_id=warehouse_id,
                    receipt_movement_id=movement.id,
                    quantity_opening=Decimal("10.0000"),
                    quantity_remaining=Decimal("10.0000"),
                    unit_cost=Decimal("5.0000"),
                    received_at=datetime.now(timezone.utc),
                )
            )
            count = StockCount(tenant_id=t1, property_id=property_id, warehouse_id=warehouse_id, count_number="CNT-1", counted_at=datetime.now(timezone.utc), created_by=u1)
            session.add(count)
            await session.flush()
            session.add(
                StockCountLine(
                    tenant_id=t1,
                    property_id=property_id,
                    stock_count_id=count.id,
                    item_id=item_id,
                    counted_quantity=Decimal("9.0000"),
                    system_quantity=Decimal("10.0000"),
                    variance_quantity=Decimal("-1.0000"),
                    unit_cost=Decimal("5.0000"),
                )
            )

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(_movement(t1, property_id, item_id, warehouse_id, location_id, uom_id, u1, "mov-1", "receipt", Decimal("1.0000")))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(_movement(t1, property_id, item_id, warehouse_id, location_id, uom_id, u1, "mov-2", "issue", Decimal("5.0000")))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    StockBalance(
                        tenant_id=t1,
                        item_id=item_id,
                        warehouse_id=warehouse_id,
                        location_id=location_id,
                        quantity=Decimal("1.0000"),
                        average_cost=Decimal("1.0000"),
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            movements = (await session.execute(text("SELECT count(*) FROM inventory.stock_movement"))).scalar_one()
            assert movements == 1
            balance = (await session.execute(text("SELECT quantity FROM inventory.stock_balance"))).scalar_one()
            assert balance == Decimal("10.0000")

        async with tenant_session(t2) as session:
            movements = (await session.execute(text("SELECT count(*) FROM inventory.stock_movement"))).scalar_one()
            assert movements == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (StockCountLine, StockCount, CostLayer, StockBalance, StockMovement):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(Location).where(Location.tenant_id == tenant_id))
                await session.execute(delete(Warehouse).where(Warehouse.tenant_id == tenant_id))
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


def test_inventory_ledger() -> None:
    asyncio.run(_run())
