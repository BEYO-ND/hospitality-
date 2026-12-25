"""Integration test: reporting projections and read-only API (R-18).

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
from app.models.finance import AccountingBook
from app.models.guests import Folio, FolioLine, GuestProfile
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.integrations import OutboxEvent
from app.models.inventory import Category as InvCategory
from app.models.inventory import Item, StockBalance, Uom, Warehouse
from app.models.organization import LegalEntity, Organization, Property
from app.models.pms import AccommodationCategory, AccommodationUnit
from app.models.pms_reservation import Reservation
from app.models.tenancy import Tenant
from app.services.modules import module_code_for
from app.services.reporting import project_event, project_revenue, project_stock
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
    tenant_id = uuid.uuid4()
    user_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"rep-{suffix}", name="Reporting", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"rep-{suffix}@example.com", display_name="Reporting User"))
        permission = (await session.execute(text("SELECT id FROM identity.permission WHERE code = 'reporting.read'"))).scalar_one_or_none()
        if permission is None:
            row = Permission(code="reporting.read", module_code=module_code_for("reporting"))
            session.add(row)
            await session.flush()
            permission = row.id
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            org = Organization(tenant_id=tenant_id, code="org", name="Org", organization_type="operating", created_by=user_id)
            session.add(org)
            await session.flush()
            prop = Property(tenant_id=tenant_id, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=user_id)
            entity = LegalEntity(tenant_id=tenant_id, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=user_id)
            session.add_all([prop, entity])
            await session.flush()
            book = AccountingBook(tenant_id=tenant_id, legal_entity_id=entity.id, code="MAIN", name="Main", book_type="operational", created_by=user_id)
            session.add(book)
            await session.flush()
            category = AccommodationCategory(tenant_id=tenant_id, property_id=prop.id, code="DLX", name="Deluxe", category_type="room", created_by=user_id)
            session.add(category)
            await session.flush()
            unit = AccommodationUnit(tenant_id=tenant_id, property_id=prop.id, accommodation_category_id=category.id, code="101", created_by=user_id)
            guest = GuestProfile(tenant_id=tenant_id, guest_type="individual", first_name="Ada", last_name="Guest", created_by=user_id)
            session.add_all([unit, guest])
            await session.flush()
            reservation = Reservation(
                tenant_id=tenant_id,
                property_id=prop.id,
                code="R1",
                guest_profile_id=guest.id,
                accommodation_category_id=category.id,
                accommodation_unit_id=unit.id,
                status_code="checked_in",
                check_in_date=date(2027, 3, 1),
                check_out_date=date(2027, 3, 3),
                base_amount=Decimal("200.0000"),
                total_amount=Decimal("200.0000"),
                created_by=user_id,
            )
            session.add(reservation)
            await session.flush()
            event = OutboxEvent(
                tenant_id=tenant_id,
                event_type="reservation.checked_in",
                property_id=prop.id,
                occurred_at=datetime.now(timezone.utc),
                aggregate_type="reservation",
                aggregate_id=reservation.id,
            )
            session.add(event)
            await session.flush()
            event_id = event.event_id

            folio = Folio(
                tenant_id=tenant_id,
                property_id=prop.id,
                code="F1",
                guest_profile_id=guest.id,
                legal_entity_id=entity.id,
                accounting_book_id=book.id,
                source_type="walk_in",
                opened_at=datetime.now(timezone.utc),
                created_by=user_id,
            )
            session.add(folio)
            await session.flush()
            session.add(
                FolioLine(
                    tenant_id=tenant_id,
                    property_id=prop.id,
                    folio_id=folio.id,
                    idempotency_key="line-1",
                    line_type="room_charge",
                    source_module="pms",
                    description="Room",
                    quantity=Decimal("1.0000"),
                    unit_amount=Decimal("150.0000"),
                    amount=Decimal("150.0000"),
                    created_by=user_id,
                )
            )

            inv_category = InvCategory(tenant_id=tenant_id, code="SUP", name="Supplies", created_by=user_id)
            uom = Uom(tenant_id=tenant_id, code="EA", name="Each", dimension="quantity")
            session.add_all([inv_category, uom])
            await session.flush()
            item = Item(tenant_id=tenant_id, category_id=inv_category.id, base_uom_id=uom.id, code="CHEM", name="Chemical", created_by=user_id)
            session.add(item)
            await session.flush()
            warehouse = Warehouse(tenant_id=tenant_id, property_id=prop.id, code="MAIN", name="Main", warehouse_type="main_store", created_by=user_id)
            session.add(warehouse)
            await session.flush()
            session.add(
                StockBalance(tenant_id=tenant_id, item_id=item.id, warehouse_id=warehouse.id, quantity=Decimal("5.0000"), average_cost=Decimal("2.0000"))
            )

            role = Role(tenant_id=tenant_id, code="reporter", name="Reporter", created_by=user_id)
            membership = TenantMembership(tenant_id=tenant_id, user_id=user_id, status="active", created_by=user_id)
            session.add_all([role, membership])
            await session.flush()
            session.add(RolePermission(tenant_id=tenant_id, role_id=role.id, permission_id=permission, created_by=user_id))
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=membership.id,
                    role_id=role.id,
                    assigned_by=user_id,
                    assigned_at=datetime.now(timezone.utc),
                )
            )
            property_id, membership_id = prop.id, membership.id

        async with tenant_session(tenant_id) as session:
            event = await session.get(OutboxEvent, event_id)
            await project_event(session, event=event)
        async with tenant_session(tenant_id) as session:
            event = await session.get(OutboxEvent, event_id)
            await project_event(session, event=event)
            await project_revenue(session, tenant_id=tenant_id, property_id=property_id, start_date=date(2026, 1, 1), end_date=date(2027, 12, 31))
            await project_stock(session, tenant_id=tenant_id)

        async with tenant_session(tenant_id) as session:
            occupancy = (await session.execute(text("SELECT stay_date, rooms_occupied FROM reporting.occupancy_daily ORDER BY stay_date"))).all()
            assert [row.rooms_occupied for row in occupancy] == [1, 1]
            assert [row.stay_date for row in occupancy] == [date(2027, 3, 1), date(2027, 3, 2)]
            checkpoint = (await session.execute(text("SELECT processed_count FROM reporting.projection_checkpoint"))).scalar_one()
            assert checkpoint == 2
            revenue = (await session.execute(text("SELECT amount FROM reporting.revenue_daily WHERE line_type = 'room_charge'"))).scalar_one()
            assert revenue == Decimal("150.0000")
            stock = (await session.execute(text("SELECT value_amount FROM reporting.stock_value"))).scalar_one()
            assert stock == Decimal("10.0000")

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            report = await client.get("/api/v1/reports/occupancy?start_date=2027-03-01&end_date=2027-03-31", headers=headers)
            assert report.status_code == 200
            assert [row["rooms_occupied"] for row in report.json()] == [1, 1]
            assert report.json()[0]["property_name"]
            revenue_report = await client.get(
                "/api/v1/reports/revenue?start_date=2026-01-01&end_date=2027-12-31", headers=headers
            )
            assert revenue_report.status_code == 200
            assert revenue_report.json()[0]["property_code"]
            stock_report = await client.get("/api/v1/reports/stock", headers=headers)
            assert stock_report.status_code == 200
            assert len(stock_report.json()) == 1
            assert stock_report.json()[0]["item_name"] and stock_report.json()[0]["warehouse_name"]
    finally:
        async with tenant_session(tenant_id) as session:
            for table in ("reporting.occupancy_daily", "reporting.revenue_daily", "reporting.stock_value", "reporting.projection_checkpoint"):
                await session.execute(text(f"DELETE FROM {table}"))
            for model in (FolioLine, Folio, StockBalance, Warehouse, Item, Uom, InvCategory):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Reservation).where(Reservation.tenant_id == tenant_id))
            await session.execute(delete(OutboxEvent).where(OutboxEvent.tenant_id == tenant_id))
            await session.execute(delete(AccommodationUnit).where(AccommodationUnit.tenant_id == tenant_id))
            await session.execute(delete(AccommodationCategory).where(AccommodationCategory.tenant_id == tenant_id))
            await session.execute(delete(GuestProfile).where(GuestProfile.tenant_id == tenant_id))
            for model in (AccountingBook, Property, LegalEntity, Organization, TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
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


def test_reporting_projections() -> None:
    asyncio.run(_run())
