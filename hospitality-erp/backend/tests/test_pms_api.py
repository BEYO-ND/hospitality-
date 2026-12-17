"""API tests for the PMS reservation lifecycle (R-13).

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
from app.models.guests import GuestProfile
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.integrations import OutboxEvent
from app.models.organization import Organization, Property
from app.models.pms import AccommodationCategory, AccommodationUnit
from app.models.pms_reservation import Reservation, ReservationChange, ReservationNightlyRate
from app.models.tenancy import Tenant
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "pms.reservation.read",
    "pms.reservation.create",
    "pms.reservation.confirm",
    "pms.reservation.checkin",
    "pms.reservation.checkout",
    "pms.reservation.cancel",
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
        session.add(Tenant(id=tenant_id, code=f"pmsapi-{suffix}", name="PMS API Tenant", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"pmsapi-{suffix}@example.com", display_name="PMS API User"))
        permission_ids = []
        for code in PERMISSION_CODES:
            existing = (await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code="pms")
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
            category = AccommodationCategory(tenant_id=tenant_id, property_id=prop.id, code="DLX", name="Deluxe", category_type="room", created_by=user_id)
            session.add(category)
            await session.flush()
            unit = AccommodationUnit(tenant_id=tenant_id, property_id=prop.id, accommodation_category_id=category.id, code="101", created_by=user_id)
            guest = GuestProfile(tenant_id=tenant_id, guest_type="individual", first_name="Ada", last_name="Guest", created_by=user_id)
            session.add_all([unit, guest])
            await session.flush()
            role = Role(tenant_id=tenant_id, code="front-desk", name="Front Desk", created_by=user_id)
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
            property_id, category_id, unit_id, guest_id = prop.id, category.id, unit.id, guest.id
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            no_context = await client.get("/api/v1/reservations")
            assert no_context.status_code == 401

            tentative = await client.post(
                "/api/v1/reservations",
                json={
                    "property_id": str(property_id),
                    "guest_profile_id": str(guest_id),
                    "accommodation_category_id": str(category_id),
                    "check_in_date": "2027-01-10",
                    "check_out_date": "2027-01-12",
                    "base_amount": "200.0000",
                },
                headers=headers,
            )
            assert tentative.status_code == 201
            tentative_id = tentative.json()["id"]
            assert tentative.json()["status_code"] == "tentative"

            no_unit_confirm = await client.post(f"/api/v1/reservations/{tentative_id}/confirm", json={}, headers=headers)
            assert no_unit_confirm.status_code == 422

            confirmed = await client.post(
                "/api/v1/reservations",
                json={
                    "property_id": str(property_id),
                    "guest_profile_id": str(guest_id),
                    "accommodation_category_id": str(category_id),
                    "accommodation_unit_id": str(unit_id),
                    "status_code": "confirmed",
                    "check_in_date": "2027-02-10",
                    "check_out_date": "2027-02-12",
                    "base_amount": "300.0000",
                },
                headers=headers,
            )
            assert confirmed.status_code == 201
            confirmed_id = confirmed.json()["id"]

            overlap = await client.post(
                "/api/v1/reservations",
                json={
                    "property_id": str(property_id),
                    "guest_profile_id": str(guest_id),
                    "accommodation_category_id": str(category_id),
                    "accommodation_unit_id": str(unit_id),
                    "status_code": "confirmed",
                    "check_in_date": "2027-02-11",
                    "check_out_date": "2027-02-13",
                    "base_amount": "100.0000",
                },
                headers=headers,
            )
            assert overlap.status_code == 409

            checkin = await client.post(f"/api/v1/reservations/{confirmed_id}/check-in", json={}, headers=headers)
            assert checkin.status_code == 200
            assert checkin.json()["status_code"] == "checked_in"

            checkout = await client.post(f"/api/v1/reservations/{confirmed_id}/check-out", json={}, headers=headers)
            assert checkout.status_code == 200
            assert checkout.json()["status_code"] == "checked_out"

            late_cancel = await client.post(f"/api/v1/reservations/{confirmed_id}/cancel", json={}, headers=headers)
            assert late_cancel.status_code == 409

            listing = await client.get("/api/v1/reservations", headers=headers)
            assert listing.status_code == 200
            assert len(listing.json()) == 2

        async with tenant_session(tenant_id) as session:
            events = (await session.execute(text("SELECT event_type FROM integrations.outbox_event ORDER BY event_type"))).scalars().all()
            assert events == ["reservation.checked_in", "reservation.checked_out", "reservation.confirmed"]
            changes = (await session.execute(text("SELECT count(*) FROM pms.reservation_change"))).scalar_one()
            assert changes == 4
            nights = (await session.execute(text("SELECT count(*) FROM pms.reservation_nightly_rate"))).scalar_one()
            assert nights == 4
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (ReservationChange, ReservationNightlyRate, Reservation, OutboxEvent, GuestProfile):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            for model in (AccommodationUnit, AccommodationCategory, Property, TenantMembershipRole, RolePermission, TenantMembership, Role):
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


def test_pms_reservation_api() -> None:
    asyncio.run(_run())
