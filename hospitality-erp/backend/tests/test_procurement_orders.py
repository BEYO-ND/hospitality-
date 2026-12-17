"""Integration test: purchase orders and goods receipts.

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
from app.models.inventory import Category, Item, Uom, Warehouse
from app.models.organization import LegalEntity, Organization, Property
from app.models.procurement import (
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseApproval,
    PurchaseOrder,
    PurchaseOrderLine,
    Supplier,
    SupplierInvoice,
    SupplierInvoiceLine,
    SupplierPaymentRequest,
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
        session.add(Tenant(id=t1, code=f"po-one-{suffix}", name="PO One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"po-two-{suffix}", name="PO Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"po-{suffix}@example.com", display_name="PO User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            entity = LegalEntity(tenant_id=t1, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=u1)
            session.add_all([prop, entity])
            await session.flush()
            supplier = Supplier(tenant_id=t1, code="SUP", name="Supplier", supplier_type="goods", created_by=u1)
            category = Category(tenant_id=t1, code="FOOD", name="Food", created_by=u1)
            uom = Uom(tenant_id=t1, code="KG", name="Kilogram", dimension="weight")
            session.add_all([supplier, category, uom])
            await session.flush()
            warehouse = Warehouse(tenant_id=t1, property_id=prop.id, code="MAIN", name="Main", warehouse_type="main_store", created_by=u1)
            item = Item(tenant_id=t1, category_id=category.id, base_uom_id=uom.id, code="RICE", name="Rice", created_by=u1)
            session.add_all([warehouse, item])
            await session.flush()
            order = PurchaseOrder(
                tenant_id=t1,
                property_id=prop.id,
                legal_entity_id=entity.id,
                supplier_id=supplier.id,
                order_number="PO-1",
                order_date=date(2026, 12, 17),
                status="issued",
                created_by=u1,
            )
            session.add(order)
            await session.flush()
            line = PurchaseOrderLine(
                tenant_id=t1,
                property_id=prop.id,
                purchase_order_id=order.id,
                line_no=1,
                inventory_item_id=item.id,
                uom_id=uom.id,
                ordered_quantity=Decimal("10.0000"),
                unit_cost=Decimal("5.0000"),
            )
            session.add(line)
            await session.flush()
            receipt = GoodsReceipt(
                tenant_id=t1,
                property_id=prop.id,
                legal_entity_id=entity.id,
                supplier_id=supplier.id,
                purchase_order_id=order.id,
                warehouse_id=warehouse.id,
                receipt_number="GR-1",
                received_date=date(2026, 12, 17),
                created_by=u1,
            )
            session.add(receipt)
            await session.flush()
            session.add(
                GoodsReceiptLine(
                    tenant_id=t1,
                    property_id=prop.id,
                    goods_receipt_id=receipt.id,
                    purchase_order_line_id=line.id,
                    inventory_item_id=item.id,
                    uom_id=uom.id,
                    line_no=1,
                    received_quantity=Decimal("5.0000"),
                    unit_cost=Decimal("5.0000"),
                    total_cost=Decimal("25.0000"),
                )
            )
            session.add(
                PurchaseApproval(
                    tenant_id=t1,
                    property_id=prop.id,
                    purchase_order_id=order.id,
                    approver_id=u1,
                    step_no=1,
                    decision="approved",
                    decided_at=datetime.now(timezone.utc),
                )
            )
            invoice = SupplierInvoice(
                tenant_id=t1,
                property_id=prop.id,
                legal_entity_id=entity.id,
                supplier_id=supplier.id,
                purchase_order_id=order.id,
                invoice_number="INV-1",
                invoice_date=date(2026, 12, 17),
                total_amount=Decimal("25.0000"),
                created_by=u1,
            )
            session.add(invoice)
            await session.flush()
            session.add(
                SupplierInvoiceLine(
                    tenant_id=t1,
                    property_id=prop.id,
                    supplier_invoice_id=invoice.id,
                    purchase_order_line_id=line.id,
                    inventory_item_id=item.id,
                    uom_id=uom.id,
                    line_no=1,
                    quantity=Decimal("5.0000"),
                    unit_cost=Decimal("5.0000"),
                )
            )
            session.add(
                SupplierPaymentRequest(
                    tenant_id=t1,
                    property_id=prop.id,
                    legal_entity_id=entity.id,
                    supplier_id=supplier.id,
                    supplier_invoice_id=invoice.id,
                    amount=Decimal("25.0000"),
                    created_by=u1,
                )
            )
            order_id, _line_id, property_id = order.id, line.id, prop.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    PurchaseOrder(
                        tenant_id=t1,
                        property_id=property_id,
                        legal_entity_id=entity.id,
                        supplier_id=supplier.id,
                        order_number="PO-1",
                        order_date=date(2026, 12, 17),
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    PurchaseApproval(
                        tenant_id=t1,
                        property_id=property_id,
                        purchase_order_id=order_id,
                        approver_id=u1,
                        step_no=1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                await session.execute(text("UPDATE procurement.purchase_order_line SET received_quantity = ordered_quantity + 1"))

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    SupplierInvoice(
                        tenant_id=t1,
                        property_id=property_id,
                        legal_entity_id=entity.id,
                        supplier_id=supplier.id,
                        invoice_number="INV-1",
                        invoice_date=date(2026, 12, 17),
                        total_amount=Decimal("1.0000"),
                        created_by=u1,
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            orders = (await session.execute(text("SELECT count(*) FROM procurement.purchase_order"))).scalar_one()
            assert orders == 1
            requests = (await session.execute(text("SELECT count(*) FROM procurement.supplier_payment_request"))).scalar_one()
            assert requests == 1
            received = (await session.execute(text("SELECT received_quantity FROM procurement.goods_receipt_line"))).scalar_one()
            assert received == Decimal("5.0000")

        async with tenant_session(t2) as session:
            orders = (await session.execute(text("SELECT count(*) FROM procurement.purchase_order"))).scalar_one()
            assert orders == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (SupplierPaymentRequest, SupplierInvoiceLine, SupplierInvoice, GoodsReceiptLine, GoodsReceipt, PurchaseApproval, PurchaseOrderLine, PurchaseOrder):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(Warehouse).where(Warehouse.tenant_id == tenant_id))
                await session.execute(delete(Item).where(Item.tenant_id == tenant_id))
                await session.execute(delete(Uom).where(Uom.tenant_id == tenant_id))
                await session.execute(delete(Category).where(Category.tenant_id == tenant_id))
                await session.execute(delete(Supplier).where(Supplier.tenant_id == tenant_id))
                await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
                await session.execute(delete(LegalEntity).where(LegalEntity.tenant_id == tenant_id))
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


def test_purchase_orders_and_receipts() -> None:
    asyncio.run(_run())
