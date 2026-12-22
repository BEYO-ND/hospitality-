"""POS sales deduct stock through the inventory ledger, refunds reverse it.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import delete, text

import app.models.guests  # noqa: F401 - resolves POS cross-module FKs
import app.models.pms  # noqa: F401
import app.models.pms_reservation  # noqa: F401
import app.models.restaurant  # noqa: F401
from app.db import get_engine, get_session_factory
from app.models.identity import User
from app.models.inventory import Category, Item, StockBalance, StockMovement, Uom, Warehouse
from app.models.organization import Organization, Property
from app.models.pos import (
    HeldSale,
    PosCashMovement,
    PosPayment,
    PosReceipt,
    PosRefund,
    PosRefundLine,
    PosSale,
    PosSaleLine,
    PosShift,
    PosTerminal,
)
from app.models.tenancy import Tenant
from app.services import inventory, pos
from app.tenant_context import tenant_session

POS_TABLES = (
    HeldSale,
    PosCashMovement,
    PosRefundLine,
    PosRefund,
    PosReceipt,
    PosPayment,
    PosSaleLine,
    PosSale,
    PosShift,
    PosTerminal,
)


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
    cashier = uuid.uuid4()
    manager = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"posinv-{suffix}", name="POS Inventory", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=cashier, email=f"posinv-{suffix}@example.com", display_name="Cashier"))
        session.add(User(id=manager, email=f"posinv-mgr-{suffix}@example.com", display_name="Manager"))
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            org = Organization(tenant_id=tenant_id, code="org", name="Org", organization_type="operating", created_by=cashier)
            session.add(org)
            await session.flush()
            prop = Property(
                tenant_id=tenant_id, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=cashier
            )
            category = Category(tenant_id=tenant_id, code="FOOD", name="Food", created_by=cashier)
            uom = Uom(tenant_id=tenant_id, code="PC", name="Piece", dimension="count")
            session.add_all([prop, category, uom])
            await session.flush()
            item = Item(
                tenant_id=tenant_id, category_id=category.id, base_uom_id=uom.id, code="TEA", name="Tea", created_by=cashier
            )
            session.add(item)
            await session.flush()
            warehouse = Warehouse(
                tenant_id=tenant_id,
                property_id=prop.id,
                code="MAIN",
                name="Main",
                warehouse_type="main_store",
                created_by=cashier,
            )
            session.add(warehouse)
            await session.flush()
            terminal = PosTerminal(
                tenant_id=tenant_id,
                property_id=prop.id,
                code="T1",
                name="Till",
                inventory_warehouse_id=warehouse.id,
                created_by=cashier,
            )
            session.add(terminal)
            await session.flush()
            shift = await pos.open_shift(session, terminal_id=terminal.id, opened_by=cashier)
            sale = await pos.open_sale(
                session, terminal_id=terminal.id, shift_id=shift.id, property_id=prop.id, created_by=cashier
            )
            line = await pos.add_line(
                session,
                sale_id=sale.id,
                description="Tea",
                quantity=2,
                unit_price=Decimal("5"),
                idempotency_key="line-1",
                inventory_item_id=item.id,
            )
            await inventory.post_movement(
                session,
                tenant_id=tenant_id,
                property_id=prop.id,
                item_id=item.id,
                warehouse_id=warehouse.id,
                uom_id=uom.id,
                movement_type="receipt",
                quantity=Decimal("10"),
                source_module="test",
                idempotency_key="seed-stock",
                created_by=cashier,
            )
            sale_id = sale.id
            await pos.take_payment(
                session,
                sale_id=sale.id,
                method="cash",
                amount=Decimal("10"),
                idempotency_key="pay-1",
                created_by=cashier,
            )
            assert sale.status == "completed"
            assert line.inventory_item_id == item.id

        async with tenant_session(tenant_id) as session:
            balance = (await session.execute(text("SELECT quantity FROM inventory.stock_balance"))).scalar_one()
            assert balance == Decimal("8.0000")
            issued = (
                await session.execute(
                    text("SELECT quantity FROM inventory.stock_movement WHERE movement_type = 'issue'")
                )
            ).scalar_one()
            assert issued == Decimal("-2.0000")

        async with tenant_session(tenant_id) as session:
            refund = await pos.create_refund(
                session, sale_id=sale_id, amount=Decimal("10"), reason="Return", created_by=cashier
            )
            await pos.decide_refund(session, refund_id=refund.id, approved_by=manager, approve=True)

        async with tenant_session(tenant_id) as session:
            balance = (await session.execute(text("SELECT quantity FROM inventory.stock_balance"))).scalar_one()
            assert balance == Decimal("10.0000")
            returned = (
                await session.execute(
                    text("SELECT quantity FROM inventory.stock_movement WHERE movement_type = 'receipt' AND source_module = 'pos'")
                )
            ).scalar_one()
            assert returned == Decimal("2.0000")
    finally:
        async with tenant_session(tenant_id) as session:
            for model in POS_TABLES:
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            for model in (StockBalance, StockMovement):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            for model in (Item, Warehouse, Uom, Category):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
            await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(text("ALTER TABLE audit.platform_audit_log NO FORCE ROW LEVEL SECURITY"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(text("DELETE FROM audit.platform_audit_log WHERE tenant_id = :t"), {"t": tenant_id})
            await session.execute(text("ALTER TABLE audit.platform_audit_log ENABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log FORCE ROW LEVEL SECURITY"))
            await session.execute(delete(User).where(User.id.in_([cashier, manager])))
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_pos_stock_deduction_and_refund_reversal() -> None:
    asyncio.run(_run())
