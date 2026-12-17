"""Integration test: restaurant outlets and menus.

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
from app.models.organization import Organization, Property
from app.models.restaurant import Menu, MenuItem, MenuItemPrice, MenuSection, MenuSectionItem, Outlet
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
        session.add(Tenant(id=t1, code=f"rst-one-{suffix}", name="Rst One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"rst-two-{suffix}", name="Rst Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"rst-{suffix}@example.com", display_name="Rst User"))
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
            menu = Menu(tenant_id=t1, property_id=prop.id, outlet_id=outlet.id, code="LUNCH", name="Lunch", menu_type="food", effective_from=date(2026, 12, 1), created_by=u1)
            session.add(menu)
            await session.flush()
            section = MenuSection(tenant_id=t1, property_id=prop.id, menu_id=menu.id, code="STARTERS", name="Starters")
            session.add(section)
            await session.flush()
            item = MenuItem(tenant_id=t1, property_id=prop.id, outlet_id=outlet.id, code="SOUP", name="Soup", item_type="food", created_by=u1)
            session.add(item)
            await session.flush()
            session.add(
                MenuItemPrice(tenant_id=t1, property_id=prop.id, outlet_id=outlet.id, menu_item_id=item.id, menu_id=menu.id, amount=Decimal("8.5000"), effective_from=date(2026, 12, 1))
            )
            session.add(MenuSectionItem(tenant_id=t1, property_id=prop.id, menu_section_id=section.id, menu_item_id=item.id))
            menu_id, item_id, section_id = menu.id, item.id, section.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    MenuItemPrice(tenant_id=t1, property_id=prop.id, outlet_id=outlet.id, menu_item_id=item_id, menu_id=menu_id, amount=Decimal("9.0000"), effective_from=date(2026, 12, 1))
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(MenuSectionItem(tenant_id=t1, property_id=prop.id, menu_section_id=section_id, menu_item_id=item_id))
                await session.flush()

        async with tenant_session(t1) as session:
            price = (await session.execute(text("SELECT amount FROM restaurant.menu_item_price"))).scalar_one()
            assert price == Decimal("8.5000")
            statuses = (await session.execute(text("SELECT count(*) FROM restaurant.order_status"))).scalar_one()
            assert statuses == 7

        async with tenant_session(t2) as session:
            outlets = (await session.execute(text("SELECT count(*) FROM restaurant.outlet"))).scalar_one()
            assert outlets == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (MenuSectionItem, MenuItemPrice, MenuItem, MenuSection, Menu, Outlet):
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


def test_restaurant_menus() -> None:
    asyncio.run(_run())
