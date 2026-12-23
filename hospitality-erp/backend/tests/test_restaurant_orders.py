"""Integration test: restaurant orders, kitchen tickets and payments.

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
from app.models.organization import Organization, Property
from app.models.restaurant import (
    KitchenTicket,
    KitchenTicketLine,
    Menu,
    MenuItem,
    OrderLine,
    Outlet,
    RestaurantPayment,
    SalesOrder,
)
from app.models.tenancy import Tenant
from app.services import restaurant as restaurant_service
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
        session.add(Tenant(id=t1, code=f"ord-one-{suffix}", name="Ord One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"ord-two-{suffix}", name="Ord Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"ord-{suffix}@example.com", display_name="Ord User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            outlet = Outlet(tenant_id=t1, property_id=prop.id, code="MAIN", name="Main", outlet_type="restaurant", created_by=u1)
            session.add(outlet)
            await session.flush()
            menu = Menu(tenant_id=t1, property_id=prop.id, outlet_id=outlet.id, code="A", name="A", menu_type="food", effective_from=date(2026, 12, 1), created_by=u1)
            session.add(menu)
            await session.flush()
            item = MenuItem(tenant_id=t1, property_id=prop.id, outlet_id=outlet.id, code="SOUP", name="Soup", item_type="food", created_by=u1)
            session.add(item)
            await session.flush()
            order = SalesOrder(
                tenant_id=t1,
                property_id=prop.id,
                outlet_id=outlet.id,
                order_number="O-1",
                order_type="dine_in",
                customer_type="external_customer",
                status_code="open",
                ordered_at=datetime.now(timezone.utc),
                created_by=u1,
            )
            session.add(order)
            await session.flush()
            line = OrderLine(
                tenant_id=t1,
                property_id=prop.id,
                sales_order_id=order.id,
                idempotency_key="line-1",
                line_no=1,
                menu_item_id=item.id,
                description="Soup",
                quantity=Decimal("2.0000"),
                unit_price=Decimal("8.5000"),
            )
            session.add(line)
            await session.flush()
            ticket = KitchenTicket(tenant_id=t1, property_id=prop.id, sales_order_id=order.id, station="hot")
            session.add(ticket)
            await session.flush()
            session.add(
                KitchenTicketLine(
                    tenant_id=t1,
                    property_id=prop.id,
                    kitchen_ticket_id=ticket.id,
                    order_line_id=line.id,
                    quantity=Decimal("2.0000"),
                )
            )
            session.add(
                RestaurantPayment(
                    tenant_id=t1,
                    property_id=prop.id,
                    sales_order_id=order.id,
                    idempotency_key="pay-1",
                    method="cash",
                    amount=Decimal("17.0000"),
                    paid_at=datetime.now(timezone.utc),
                    created_by=u1,
                )
            )
            order_id, _line_id, _ticket_id = order.id, line.id, ticket.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    OrderLine(
                        tenant_id=t1,
                        property_id=prop.id,
                        sales_order_id=order_id,
                        idempotency_key="line-1",
                        line_no=2,
                        description="Duplicate",
                        quantity=Decimal("1.0000"),
                        unit_price=Decimal("1.0000"),
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                await session.execute(text("UPDATE restaurant.kitchen_ticket_line SET prepared_quantity = quantity + 1"))

        async with tenant_session(t1) as session:
            orders = (await session.execute(text("SELECT count(*) FROM restaurant.sales_order"))).scalar_one()
            assert orders == 1
            paid = (await session.execute(text("SELECT amount FROM restaurant.payment"))).scalar_one()
            assert paid == Decimal("17.0000")

        async with tenant_session(t1) as session:
            board = await restaurant_service.list_kitchen_tickets(session)
            assert len(board) == 1
            assert board[0]["station"] == "hot"
            assert board[0]["lines"][0]["description"] == "Soup"
            assert board[0]["lines"][0]["quantity"] == "2.0000"
            assert await restaurant_service.list_kitchen_tickets(session, station="cold") == []

        async with tenant_session(t2) as session:
            orders = (await session.execute(text("SELECT count(*) FROM restaurant.sales_order"))).scalar_one()
            assert orders == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (RestaurantPayment, KitchenTicketLine, KitchenTicket, OrderLine, SalesOrder, MenuItem, Menu, Outlet):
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


def test_restaurant_orders() -> None:
    asyncio.run(_run())
