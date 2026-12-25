"""API tests for inventory movements and weighted-average balances.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.inventory import (
    Batch,
    Category,
    Item,
    Location,
    ReorderRule,
    StockBalance,
    StockCount,
    StockCountLine,
    StockMovement,
    Uom,
    UomConversion,
    Warehouse,
)
from app.models.organization import Organization, Property
from app.models.tenancy import Tenant
from app.services.modules import module_code_for
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "inventory.balance.read",
    "inventory.category.read",
    "inventory.movement.read",
    "inventory.movement.create",
    "inventory.count.create",
    "inventory.count.read",
    "inventory.count.post",
    "inventory.uom.read",
    "inventory.uom.create",
    "inventory.item.read",
    "inventory.item.create",
    "inventory.warehouse.read",
    "inventory.warehouse.create",
    "inventory.location.read",
    "inventory.location.create",
    "inventory.batch.read",
    "inventory.batch.create",
    "inventory.reorder.read",
    "inventory.reorder.create",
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
        session.add(Tenant(id=tenant_id, code=f"invapi-{suffix}", name="Inventory API", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"invapi-{suffix}@example.com", display_name="Inventory API User"))
        permission_ids = []
        for code in PERMISSION_CODES:
            existing = (await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code=module_code_for("inventory"))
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
            session.add(prop)
            await session.flush()
            category = Category(tenant_id=tenant_id, code="FOOD", name="Food", created_by=user_id)
            kg = Uom(tenant_id=tenant_id, code="KG", name="Kilogram", dimension="weight")
            g = Uom(tenant_id=tenant_id, code="G", name="Gram", dimension="weight")
            session.add_all([category, kg, g])
            await session.flush()
            session.add(
                UomConversion(tenant_id=tenant_id, from_uom_id=g.id, to_uom_id=kg.id, factor=Decimal("0.001000"), effective_from=date(2026, 1, 1))
            )
            item = Item(tenant_id=tenant_id, category_id=category.id, base_uom_id=kg.id, code="RICE", name="Rice", created_by=user_id)
            session.add(item)
            await session.flush()
            warehouse = Warehouse(tenant_id=tenant_id, property_id=prop.id, code="MAIN", name="Main", warehouse_type="main_store", created_by=user_id)
            session.add(warehouse)
            await session.flush()
            role = Role(tenant_id=tenant_id, code="store", name="Store", created_by=user_id)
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
            property_id, item_id, warehouse_id, kg_id, g_id = prop.id, item.id, warehouse.id, kg.id, g.id
            category_id = category.id
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            uoms = await client.get("/api/v1/uoms", headers=headers)
            assert uoms.status_code == 200
            assert len(uoms.json()) == 2
            new_uom = await client.post("/api/v1/uoms", json={"code": "L", "name": "Litre", "dimension": "volume"}, headers=headers)
            assert new_uom.status_code == 201
            duplicate_uom = await client.post("/api/v1/uoms", json={"code": "L", "name": "Litre", "dimension": "volume"}, headers=headers)
            assert duplicate_uom.status_code == 409
            categories = await client.get("/api/v1/categories", headers=headers)
            assert len(categories.json()) == 1

            items = await client.get("/api/v1/items", headers=headers)
            assert len(items.json()) == 1
            new_item = await client.post(
                "/api/v1/items",
                json={"category_id": str(category_id), "base_uom_id": str(kg_id), "code": "OIL", "name": "Oil"},
                headers=headers,
            )
            assert new_item.status_code == 201
            warehouses = await client.get("/api/v1/warehouses", headers=headers)
            assert len(warehouses.json()) == 1
            new_warehouse = await client.post(
                "/api/v1/warehouses",
                json={"property_id": str(property_id), "code": "BAR", "name": "Bar store", "warehouse_type": "kitchen"},
                headers=headers,
            )
            assert new_warehouse.status_code == 201
            location = await client.post(
                f"/api/v1/warehouses/{new_warehouse.json()['id']}/locations", json={"code": "B1", "name": "Shelf"}, headers=headers
            )
            assert location.status_code == 201
            locations = await client.get(f"/api/v1/warehouses/{new_warehouse.json()['id']}/locations", headers=headers)
            assert len(locations.json()) == 1

            batch = await client.post(
                "/api/v1/batches",
                json={"property_id": str(property_id), "item_id": str(item_id), "batch_number": "LOT-1"},
                headers=headers,
            )
            assert batch.status_code == 201
            duplicate_batch = await client.post(
                "/api/v1/batches",
                json={"property_id": str(property_id), "item_id": str(item_id), "batch_number": "LOT-1"},
                headers=headers,
            )
            assert duplicate_batch.status_code == 409
            batches = await client.get("/api/v1/batches", headers=headers)
            assert len(batches.json()) == 1

            conversion = await client.post(
                "/api/v1/uom-conversions",
                json={"from_uom_id": str(kg_id), "to_uom_id": str(g_id), "factor": "1000", "effective_from": "2026-01-01"},
                headers=headers,
            )
            assert conversion.status_code == 201
            duplicate_conversion = await client.post(
                "/api/v1/uom-conversions",
                json={"from_uom_id": str(kg_id), "to_uom_id": str(g_id), "factor": "1000", "effective_from": "2026-01-01"},
                headers=headers,
            )
            assert duplicate_conversion.status_code == 409
            conversions = await client.get("/api/v1/uom-conversions", headers=headers)
            assert len(conversions.json()) == 2

            reorder = await client.post(
                "/api/v1/reorder-rules",
                json={
                    "item_id": str(item_id),
                    "warehouse_id": str(warehouse_id),
                    "reorder_level": "10.0000",
                    "reorder_quantity": "25.0000",
                },
                headers=headers,
            )
            assert reorder.status_code == 201
            invalid_reorder = await client.post(
                "/api/v1/reorder-rules",
                json={"item_id": str(item_id), "reorder_level": "10", "reorder_quantity": "0"},
                headers=headers,
            )
            assert invalid_reorder.status_code == 422
            reorder_list = await client.get("/api/v1/reorder-rules", headers=headers)
            assert len(reorder_list.json()) == 1
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            def movement(key: str, qty: str, cost: str | None, uom: str = str(kg_id), mtype: str = "receipt") -> dict:
                return {
                    "property_id": str(property_id),
                    "item_id": str(item_id),
                    "warehouse_id": str(warehouse_id),
                    "uom_id": uom,
                    "movement_type": mtype,
                    "quantity": qty,
                    "source_module": "test",
                    "idempotency_key": key,
                    "unit_cost": cost,
                }

            first = await client.post("/api/v1/stock-movements", json=movement("m1", "10.0000", "5.0000"), headers=headers)
            assert first.status_code == 201
            second = await client.post("/api/v1/stock-movements", json=movement("m2", "10.0000", "7.0000"), headers=headers)
            assert second.status_code == 201

            duplicate = await client.post("/api/v1/stock-movements", json=movement("m1", "10.0000", "5.0000"), headers=headers)
            assert duplicate.status_code == 201
            assert duplicate.json()["id"] == first.json()["id"]

            issue = await client.post("/api/v1/stock-movements", json=movement("m3", "5.0000", None, mtype="issue"), headers=headers)
            assert issue.status_code == 201

            converted = await client.post("/api/v1/stock-movements", json=movement("m4", "1000.0000", "6.0000", uom=str(g_id)), headers=headers)
            assert converted.status_code == 201

            too_much = await client.post("/api/v1/stock-movements", json=movement("m5", "999.0000", None, mtype="issue"), headers=headers)
            assert too_much.status_code == 409

            balances = await client.get("/api/v1/stock-balances", headers=headers)
            assert balances.status_code == 200
            row = balances.json()[0]
            assert row["quantity"] == "16.0000"
            assert row["item_name"] and row["warehouse_name"]

            movements = await client.get("/api/v1/stock-movements", headers=headers)
            assert movements.status_code == 200
            assert len(movements.json()) == 4
            assert all(m["item_name"] and "posted_at" in m for m in movements.json())
            assert all(item.get("base_uom_id") for item in items.json())

            count = await client.post(
                "/api/v1/stock-counts",
                json={
                    "property_id": str(property_id),
                    "warehouse_id": str(warehouse_id),
                    "count_number": "CNT-1",
                    "counted_at": datetime.now(timezone.utc).isoformat(),
                },
                headers=headers,
            )
            assert count.status_code == 201
            count_id = count.json()["id"]
            count_lines = await client.post(
                f"/api/v1/stock-counts/{count_id}/lines",
                json={"lines": [{"item_id": str(item_id), "counted_quantity": "7.0000"}]},
                headers=headers,
            )
            assert count_lines.status_code == 201
            assert count_lines.json()["variance"] == "-9.0000"
            posted = await client.post(f"/api/v1/stock-counts/{count_id}/post", headers=headers)
            assert posted.status_code == 200
            posted_again = await client.post(f"/api/v1/stock-counts/{count_id}/post", headers=headers)
            assert posted_again.status_code == 409
            detail = await client.get(f"/api/v1/stock-counts/{count_id}", headers=headers)
            assert detail.status_code == 200
            assert detail.json()["lines"][0]["adjustment_movement_id"] is not None

        async with tenant_session(tenant_id) as session:
            avg = (await session.execute(text("SELECT average_cost FROM inventory.stock_balance"))).scalar_one()
            # 10@5 + 10@7 = 120/20 = 6.0000; issue 5 keeps 6.0000; +1kg@6 keeps 6.0000
            assert avg == Decimal("6.0000")
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (ReorderRule, Batch, StockCountLine, StockCount, StockBalance, StockMovement, Location, Warehouse, Item, UomConversion, Uom, Category):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            for model in (TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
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


def test_inventory_movement_api() -> None:
    asyncio.run(_run())
