"""Integration test: procurement foundation.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.identity import User
from app.models.inventory import Batch, Category, Item, Uom, Warehouse
from app.models.organization import Organization, Property
from app.models.procurement import PurchaseApproval, PurchaseRequest, PurchaseRequestLine, Supplier, SupplierContact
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
        session.add(Tenant(id=t1, code=f"prc-one-{suffix}", name="Prc One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"prc-two-{suffix}", name="Prc Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"prc-{suffix}@example.com", display_name="Prc User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            supplier = Supplier(tenant_id=t1, code="SUP1", name="Supplier One", supplier_type="goods", created_by=u1)
            session.add(supplier)
            await session.flush()
            session.add(SupplierContact(tenant_id=t1, supplier_id=supplier.id, contact_name="Alice", email="alice@example.com", is_primary=True))
            request = PurchaseRequest(
                tenant_id=t1, property_id=prop.id, request_number="PR-1", requested_by=u1, status="submitted"
            )
            session.add(request)
            await session.flush()
            session.add(
                PurchaseRequestLine(
                    tenant_id=t1,
                    property_id=prop.id,
                    purchase_request_id=request.id,
                    line_no=1,
                    description="Cleaning chemicals",
                    quantity=Decimal("5.0000"),
                    estimated_unit_cost=Decimal("12.0000"),
                )
            )
            supplier_id, request_id, property_id = supplier.id, request.id, prop.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(SupplierContact(tenant_id=t1, supplier_id=supplier_id, contact_name="Bob", phone="123", is_primary=True))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    PurchaseApproval(tenant_id=t1, property_id=property_id, approver_id=u1, step_no=1)
                )
                await session.flush()

        async with tenant_session(t1) as session:
            session.add(
                PurchaseApproval(
                    tenant_id=t1,
                    property_id=property_id,
                    purchase_request_id=request_id,
                    approver_id=u1,
                    step_no=1,
                    decision="approved",
                    decided_at=datetime.now(timezone.utc),
                )
            )

        async with tenant_session(t1) as session:
            category = Category(tenant_id=t1, code="SUP", name="Supplies", created_by=u1)
            uom = Uom(tenant_id=t1, code="EA", name="Each", dimension="quantity")
            session.add_all([category, uom])
            await session.flush()
            item = Item(tenant_id=t1, category_id=category.id, base_uom_id=uom.id, code="CHEM", name="Chemical", created_by=u1)
            session.add(item)
            warehouse = Warehouse(tenant_id=t1, property_id=property_id, code="MAIN", name="Main", warehouse_type="main_store", created_by=u1)
            session.add(warehouse)
            await session.flush()
            session.add(Batch(tenant_id=t1, property_id=property_id, item_id=item.id, batch_number="B-1", supplier_id=supplier_id))

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                item_id = (await session.execute(text("SELECT id FROM inventory.item"))).scalar_one()
                warehouse_id = (await session.execute(text("SELECT id FROM inventory.warehouse"))).scalar_one()
                session.add(Batch(tenant_id=t1, property_id=property_id, item_id=item_id, batch_number="B-2", supplier_id=uuid.uuid4()))
                await session.flush()

        async with tenant_session(t1) as session:
            suppliers = (await session.execute(text("SELECT count(*) FROM procurement.supplier"))).scalar_one()
            assert suppliers == 1
            contacts = (await session.execute(text("SELECT count(*) FROM procurement.supplier_contact"))).scalar_one()
            assert contacts == 1

        async with tenant_session(t2) as session:
            suppliers = (await session.execute(text("SELECT count(*) FROM procurement.supplier"))).scalar_one()
            assert suppliers == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (Batch, Warehouse, Item, Uom, Category):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                for model in (PurchaseApproval, PurchaseRequestLine, PurchaseRequest, SupplierContact, Supplier):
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


def test_procurement_foundation() -> None:
    asyncio.run(_run())
