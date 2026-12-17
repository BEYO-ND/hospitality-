"""Integration test: meal packages and recipes (R-20).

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
from app.models.inventory import Uom
from app.models.meal_packages import (
    MealPackage,
    MealPackageItem,
    MealPackageRevision,
    MealPackageRevisionItem,
    MenuItemRecipe,
    Recipe,
    RecipeVersion,
)
from app.models.organization import Organization, Property
from app.models.restaurant import MenuItem, Outlet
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
        session.add(Tenant(id=t1, code=f"mp-one-{suffix}", name="MP One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"mp-two-{suffix}", name="MP Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"mp-{suffix}@example.com", display_name="MP User"))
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
            item = MenuItem(tenant_id=t1, property_id=prop.id, outlet_id=outlet.id, code="SOUP", name="Soup", item_type="food", created_by=u1)
            session.add(item)
            await session.flush()
            uom = Uom(tenant_id=t1, code="KG", name="Kilogram", dimension="weight")
            session.add(uom)
            await session.flush()

            package = MealPackage(
                tenant_id=t1,
                property_id=prop.id,
                outlet_id=outlet.id,
                code="HB",
                name="Half Board",
                current_price_amount=Decimal("45.0000"),
                current_revision_no=1,
                effective_from=date(2026, 12, 1),
                created_by=u1,
            )
            session.add(package)
            await session.flush()
            revision = MealPackageRevision(
                tenant_id=t1,
                property_id=prop.id,
                meal_package_id=package.id,
                revision_no=1,
                code_snapshot="HB",
                name_snapshot="Half Board",
                price_amount=Decimal("45.0000"),
                status_snapshot="active",
                effective_from=date(2026, 12, 1),
                changed_by=u1,
                changed_at=datetime.now(timezone.utc),
            )
            session.add(revision)
            await session.flush()
            session.add(MealPackageItem(tenant_id=t1, property_id=prop.id, meal_package_id=package.id, menu_item_id=item.id, quantity=Decimal("1.0000")))
            session.add(
                MealPackageRevisionItem(
                    tenant_id=t1,
                    property_id=prop.id,
                    meal_package_revision_id=revision.id,
                    menu_item_id=item.id,
                    quantity=Decimal("1.0000"),
                    unit_price_snapshot=Decimal("10.0000"),
                )
            )
            package_id, _revision_id, item_id = package.id, revision.id, item.id

            recipe = Recipe(tenant_id=t1, property_id=prop.id, code="RCP", name="Soup recipe", created_by=u1)
            session.add(recipe)
            await session.flush()
            version = RecipeVersion(
                tenant_id=t1,
                property_id=prop.id,
                recipe_id=recipe.id,
                version_no=1,
                yield_quantity=Decimal("10.0000"),
                uom_id=uom.id,
                effective_from=date(2026, 12, 1),
                created_by=u1,
            )
            session.add(version)
            await session.flush()
            session.add(
                MenuItemRecipe(
                    tenant_id=t1,
                    property_id=prop.id,
                    menu_item_id=item.id,
                    recipe_version_id=version.id,
                    effective_from=date(2026, 12, 1),
                    created_by=u1,
                )
            )
            _recipe_id, version_id = recipe.id, version.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    MealPackageRevision(
                        tenant_id=t1,
                        property_id=prop.id,
                        meal_package_id=package_id,
                        revision_no=1,
                        code_snapshot="HB",
                        name_snapshot="Duplicate",
                        price_amount=Decimal("1.0000"),
                        status_snapshot="active",
                        effective_from=date(2026, 12, 1),
                        changed_by=u1,
                        changed_at=datetime.now(timezone.utc),
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(MealPackageItem(tenant_id=t1, property_id=prop.id, meal_package_id=package_id, menu_item_id=item_id, quantity=Decimal("1.0000")))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    MenuItemRecipe(
                        tenant_id=t1,
                        property_id=prop.id,
                        menu_item_id=item_id,
                        recipe_version_id=version_id,
                        effective_from=date(2026, 12, 1),
                        created_by=u1,
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            revisions = (await session.execute(text("SELECT count(*) FROM restaurant.meal_package_revision"))).scalar_one()
            assert revisions == 1
            recipes = (await session.execute(text("SELECT count(*) FROM restaurant.recipe"))).scalar_one()
            assert recipes == 1

        async with tenant_session(t2) as session:
            packages = (await session.execute(text("SELECT count(*) FROM restaurant.meal_package"))).scalar_one()
            assert packages == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (
                    MenuItemRecipe,
                    MealPackageRevisionItem,
                    MealPackageItem,
                    MealPackageRevision,
                    MealPackage,
                    RecipeVersion,
                    Recipe,
                    MenuItem,
                    Outlet,
                    Uom,
                ):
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


def test_meal_packages_and_recipes() -> None:
    asyncio.run(_run())
