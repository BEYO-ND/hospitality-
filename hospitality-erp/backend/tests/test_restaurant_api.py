"""API tests for restaurant orders and kitchen flow.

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
from app.models.finance import TaxCode, TaxRule
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.integrations import OutboxEvent
from app.models.organization import Organization, Property
from app.models.restaurant import (
    KitchenTicket,
    KitchenTicketLine,
    Menu,
    MenuItem,
    MenuItemPrice,
    OrderLine,
    Outlet,
    SalesOrder,
)
from app.models.tenancy import Tenant
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "restaurant.order.read",
    "restaurant.order.create",
    "restaurant.order.submit",
    "restaurant.order.complete",
    "restaurant.order.cancel",
    "restaurant.kitchen.update",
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
        session.add(Tenant(id=tenant_id, code=f"rsapi-{suffix}", name="Restaurant API", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"rsapi-{suffix}@example.com", display_name="Restaurant API User"))
        permission_ids = []
        for code in PERMISSION_CODES:
            existing = (await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code="restaurant")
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
            outlet = Outlet(tenant_id=tenant_id, property_id=prop.id, code="MAIN", name="Main", outlet_type="restaurant", created_by=user_id)
            session.add(outlet)
            await session.flush()
            menu = Menu(tenant_id=tenant_id, property_id=prop.id, outlet_id=outlet.id, code="A", name="A", menu_type="food", effective_from=date(2026, 1, 1), created_by=user_id)
            tax_code = TaxCode(tenant_id=tenant_id, code="VAT", name="VAT")
            session.add_all([menu, tax_code])
            await session.flush()
            session.add(
                TaxRule(
                    tenant_id=tenant_id,
                    tax_code_id=tax_code.id,
                    rate=Decimal("0.100000"),
                    calculation_order=1,
                    effective_from=date(2026, 1, 1),
                )
            )
            item = MenuItem(
                tenant_id=tenant_id,
                property_id=prop.id,
                outlet_id=outlet.id,
                code="SOUP",
                name="Soup",
                item_type="food",
                tax_code_id=tax_code.id,
                created_by=user_id,
            )
            session.add(item)
            await session.flush()
            session.add(
                MenuItemPrice(
                    tenant_id=tenant_id,
                    property_id=prop.id,
                    outlet_id=outlet.id,
                    menu_item_id=item.id,
                    menu_id=menu.id,
                    amount=Decimal("8.5000"),
                    effective_from=date(2026, 1, 1),
                )
            )
            role = Role(tenant_id=tenant_id, code="pos", name="POS", created_by=user_id)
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
            property_id, outlet_id, item_id = prop.id, outlet.id, item.id
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            order = await client.post(
                "/api/v1/orders",
                json={"property_id": str(property_id), "outlet_id": str(outlet_id)},
                headers=headers,
            )
            assert order.status_code == 201
            order_id = order.json()["id"]

            line = await client.post(
                f"/api/v1/orders/{order_id}/lines",
                json={"menu_item_id": str(item_id), "quantity": "2.0000", "idempotency_key": "line-1"},
                headers=headers,
            )
            assert line.status_code == 201
            assert line.json()["unit_price"] == "8.5000"
            assert line.json()["tax_amount"] == "1.7000"

            duplicate = await client.post(
                f"/api/v1/orders/{order_id}/lines",
                json={"menu_item_id": str(item_id), "quantity": "1.0000", "idempotency_key": "line-1"},
                headers=headers,
            )
            assert duplicate.status_code == 409

            submitted = await client.post(f"/api/v1/orders/{order_id}/submit", headers=headers)
            assert submitted.status_code == 200

            async with tenant_session(tenant_id) as session:
                ticket_line_id = (await session.execute(text("SELECT id FROM restaurant.kitchen_ticket_line"))).scalar_one()

            too_much = await client.post(
                f"/api/v1/kitchen-ticket-lines/{ticket_line_id}/prepared",
                json={"prepared_quantity": "99.0000"},
                headers=headers,
            )
            assert too_much.status_code == 409

            prepared = await client.post(
                f"/api/v1/kitchen-ticket-lines/{ticket_line_id}/prepared",
                json={"prepared_quantity": "2.0000"},
                headers=headers,
            )
            assert prepared.status_code == 200
            assert prepared.json()["status"] == "ready"

            completed = await client.post(f"/api/v1/orders/{order_id}/complete", headers=headers)
            assert completed.status_code == 200
            assert completed.json()["status_code"] == "completed"
            assert completed.json()["total_amount"] == "18.7000"

            late_cancel = await client.post(f"/api/v1/orders/{order_id}/cancel", headers=headers)
            assert late_cancel.status_code == 409

            listing = await client.get("/api/v1/orders", headers=headers)
            assert listing.status_code == 200
            assert len(listing.json()) == 1

        async with tenant_session(tenant_id) as session:
            events = (await session.execute(text("SELECT event_type FROM integrations.outbox_event"))).scalars().all()
            assert events == ["restaurant.order.completed"]
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (KitchenTicketLine, KitchenTicket, OrderLine, SalesOrder, MenuItemPrice, MenuItem, Menu, Outlet, TaxRule, TaxCode, TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(OutboxEvent).where(OutboxEvent.tenant_id == tenant_id))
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


def test_restaurant_order_api() -> None:
    asyncio.run(_run())
