"""API tests for the procurement chain: request, approval, order, receipt.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.integrations import OutboxEvent
from app.models.inventory import Category, Item, StockBalance, StockMovement, Uom, Warehouse
from app.models.organization import LegalEntity, Organization, Property
from app.models.procurement import (
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseApproval,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseRequest,
    PurchaseRequestLine,
    Supplier,
    SupplierContact,
)
from app.models.tenancy import Tenant
from app.services.modules import module_code_for
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "procurement.request.create",
    "procurement.request.submit",
    "procurement.request.approve",
    "procurement.order.create",
    "procurement.order.issue",
    "procurement.receipt.create",
    "procurement.request.read",
    "procurement.order.read",
    "procurement.supplier.read",
    "procurement.supplier.create",
    "procurement.invoice.read",
]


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
        session.add(Tenant(id=tenant_id, code=f"procapi-{suffix}", name="Procurement API", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"procapi-{suffix}@example.com", display_name="Procurement User"))
        permission_ids = []
        for code in PERMISSION_CODES:
            existing = (await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code=module_code_for("procurement"))
                session.add(row)
                await session.flush()
                existing = row.id
            permission_ids.append(existing)
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            org = Organization(tenant_id=tenant_id, code="org", name="Org", organization_type="operating", created_by=user_id)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=tenant_id, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=user_id)
            entity = LegalEntity(tenant_id=tenant_id, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=user_id)
            supplier = Supplier(tenant_id=tenant_id, code="SUP", name="Supplier", supplier_type="goods", created_by=user_id)
            session.add_all([prop, entity, supplier])
            await session.flush()
            category = Category(tenant_id=tenant_id, code="FOOD", name="Food", created_by=user_id)
            uom = Uom(tenant_id=tenant_id, code="KG", name="Kilogram", dimension="weight")
            session.add_all([category, uom])
            await session.flush()
            item = Item(tenant_id=tenant_id, category_id=category.id, base_uom_id=uom.id, code="RICE", name="Rice", created_by=user_id)
            session.add(item)
            await session.flush()
            warehouse = Warehouse(tenant_id=tenant_id, property_id=prop.id, code="MAIN", name="Main", warehouse_type="main_store", created_by=user_id)
            session.add(warehouse)
            await session.flush()
            role = Role(tenant_id=tenant_id, code="buyer", name="Buyer", created_by=user_id)
            membership = TenantMembership(tenant_id=tenant_id, user_id=user_id, status="active", created_by=user_id)
            session.add_all([role, membership])
            await session.flush()
            for permission_id in permission_ids:
                session.add(RolePermission(tenant_id=tenant_id, role_id=role.id, permission_id=permission_id, created_by=user_id))
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=membership.id,
                    role_id=role.id,
                    assigned_by=user_id,
                    assigned_at=datetime.now(timezone.utc),
                )
            )
            property_id, entity_id, supplier_id, item_id, uom_id, warehouse_id = prop.id, entity.id, supplier.id, item.id, uom.id, warehouse.id
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            suppliers = await client.get("/api/v1/suppliers", headers=headers)
            assert suppliers.status_code == 200
            assert len(suppliers.json()) == 1
            new_supplier = await client.post(
                "/api/v1/suppliers",
                json={"code": "SUP2", "name": "Supplier Two", "supplier_type": "services"},
                headers=headers,
            )
            assert new_supplier.status_code == 201
            duplicate_supplier = await client.post(
                "/api/v1/suppliers",
                json={"code": "SUP2", "name": "Supplier Two", "supplier_type": "services"},
                headers=headers,
            )
            assert duplicate_supplier.status_code == 409
            supplier_id = new_supplier.json()["id"]
            contact = await client.post(
                f"/api/v1/suppliers/{supplier_id}/contacts",
                json={"contact_name": "Alice", "email": "alice@example.com", "is_primary": True},
                headers=headers,
            )
            assert contact.status_code == 201
            second_primary = await client.post(
                f"/api/v1/suppliers/{supplier_id}/contacts",
                json={"contact_name": "Bob", "phone": "123", "is_primary": True},
                headers=headers,
            )
            assert second_primary.status_code == 409
            contacts = await client.get(f"/api/v1/suppliers/{supplier_id}/contacts", headers=headers)
            assert len(contacts.json()) == 1

            request = await client.post(
                "/api/v1/purchase-requests",
                json={
                    "property_id": str(property_id),
                    "lines": [
                        {
                            "description": "Rice",
                            "quantity": "5.0000",
                            "estimated_unit_cost": "4.0000",
                            "inventory_item_id": str(item_id),
                            "uom_id": str(uom_id),
                        }
                    ],
                },
                headers=headers,
            )
            assert request.status_code == 201
            request_id = request.json()["id"]

            early_order = await client.post(
                f"/api/v1/purchase-requests/{request_id}/orders",
                json={"supplier_id": str(supplier_id), "legal_entity_id": str(entity_id)},
                headers=headers,
            )
            assert early_order.status_code == 409

            submitted = await client.post(f"/api/v1/purchase-requests/{request_id}/submit", headers=headers)
            assert submitted.status_code == 200
            approved = await client.post(
                f"/api/v1/purchase-requests/{request_id}/approve", json={"decision": "approved"}, headers=headers
            )
            assert approved.status_code == 200
            assert approved.json()["status"] == "approved"

            order = await client.post(
                f"/api/v1/purchase-requests/{request_id}/orders",
                json={"supplier_id": str(supplier_id), "legal_entity_id": str(entity_id)},
                headers=headers,
            )
            assert order.status_code == 201
            order_id = order.json()["id"]

            issued = await client.post(f"/api/v1/purchase-orders/{order_id}/issue", headers=headers)
            assert issued.status_code == 200

            async with tenant_session(tenant_id) as session:
                po_line_id = (await session.execute(text("SELECT id FROM procurement.purchase_order_line"))).scalar_one()

            receipt = await client.post(
                f"/api/v1/purchase-orders/{order_id}/receipts",
                json={
                    "warehouse_id": str(warehouse_id),
                    "receipt_number": "GR-1",
                    "lines": [{"purchase_order_line_id": str(po_line_id), "quantity": "5.0000", "unit_cost": "4.0000"}],
                },
                headers=headers,
            )
            assert receipt.status_code == 201

            over_receipt = await client.post(
                f"/api/v1/purchase-orders/{order_id}/receipts",
                json={
                    "warehouse_id": str(warehouse_id),
                    "receipt_number": "GR-2",
                    "lines": [{"purchase_order_line_id": str(po_line_id), "quantity": "1.0000", "unit_cost": "4.0000"}],
                },
                headers=headers,
            )
            assert over_receipt.status_code == 409

            invoices = await client.get("/api/v1/supplier-invoices", headers=headers)
            assert invoices.status_code == 200
            assert invoices.json() == []

            requests = await client.get("/api/v1/purchase-requests", headers=headers)
            assert requests.status_code == 200
            assert len(requests.json()) == 1
            orders = await client.get("/api/v1/purchase-orders", headers=headers)
            assert orders.status_code == 200
            assert orders.json()[0]["status"] == "received"

        async with tenant_session(tenant_id) as session:
            balance = (await session.execute(text("SELECT quantity, average_cost FROM inventory.stock_balance"))).one()
            assert balance.quantity == Decimal("5.0000")
            assert balance.average_cost == Decimal("4.0000")
            po_status = (await session.execute(text("SELECT status FROM procurement.purchase_order"))).scalar_one()
            assert po_status == "received"
            events = (await session.execute(text("SELECT event_type FROM integrations.outbox_event"))).scalars().all()
            assert events == ["goods_receipt.posted"]
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (
                GoodsReceiptLine,
                GoodsReceipt,
                PurchaseOrderLine,
                PurchaseOrder,
                PurchaseApproval,
                PurchaseRequestLine,
                PurchaseRequest,
                StockBalance,
                StockMovement,
                Warehouse,
                Item,
                Uom,
                Category,
                SupplierContact,
                Supplier,
                OutboxEvent,
                LegalEntity,
                Property,
                TenantMembershipRole,
                RolePermission,
                TenantMembership,
                Role,
            ):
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


def test_procurement_chain_api() -> None:
    asyncio.run(_run())
