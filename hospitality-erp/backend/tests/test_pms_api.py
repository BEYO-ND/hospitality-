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
from app.models.finance import AccountingBook, DepositPolicy
from app.models.guests import Deposit, Folio, FolioLine, FolioPayment, GuestProfile, PaymentAllocation, Refund
from app.models.identity import (
    Permission,
    Role,
    RolePermission,
    SensitiveActionApproval,
    TenantMembership,
    TenantMembershipRole,
    User,
)
from app.models.integrations import OutboxEvent
from app.models.organization import LegalEntity, Organization, Property, PropertyLegalEntity
from app.models.pms import AccommodationCategory, AccommodationUnit, Rate, RatePlan, RatePlanVersion
from app.models.pms_reservation import Reservation, ReservationChange, ReservationNightlyRate
from app.models.tenancy import Tenant
from app.services.modules import module_code_for
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "pms.reservation.read",
    "pms.reservation.create",
    "pms.reservation.confirm",
    "pms.reservation.checkin",
    "pms.reservation.checkout",
    "pms.reservation.cancel",
    "guests.folio.read",
    "guests.payment.record",
    "pms.reservation.update",
    "guests.profile.read",
    "guests.profile.create",
    "guests.profile.update",
    "pms.rate_plan.read",
    "pms.rate_plan.create",
    "pms.rate_plan.version",
    "pms.rate.read",
    "pms.rate.create",
    "guests.refund.request",
    "guests.refund.approve",
    "finance.refund.process",
    "guests.deposit.apply",
    "pms.reservation.no_show",
    "guests.folio.void_line",
    "pms.availability_block.read",
    "pms.availability_block.create",
    "pms.availability_block.release",
    "pms.category.read",
    "pms.category.create",
    "pms.unit.read",
    "pms.unit.create",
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
                row = Permission(code=code, module_code=module_code_for("pms"))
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
            entity = LegalEntity(tenant_id=tenant_id, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=user_id)
            session.add(entity)
            await session.flush()
            book = AccountingBook(tenant_id=tenant_id, legal_entity_id=entity.id, code="MAIN", name="Main", book_type="operational", created_by=user_id)
            policy = DepositPolicy(
                tenant_id=tenant_id,
                code="STD",
                name="Standard deposit",
                recognition_rule="customer_deposit_liability",
                is_liability=True,
            )
            session.add_all([book, policy])
            await session.flush()
            session.add(
                PropertyLegalEntity(
                    tenant_id=tenant_id,
                    property_id=prop.id,
                    legal_entity_id=entity.id,
                    relationship_type="owned",
                    is_primary=True,
                    effective_from=date(2026, 1, 1),
                )
            )
            category = AccommodationCategory(tenant_id=tenant_id, property_id=prop.id, code="DLX", name="Deluxe", category_type="room", created_by=user_id)
            session.add(category)
            await session.flush()
            unit = AccommodationUnit(tenant_id=tenant_id, property_id=prop.id, accommodation_category_id=category.id, code="101", created_by=user_id)
            unit2 = AccommodationUnit(tenant_id=tenant_id, property_id=prop.id, accommodation_category_id=category.id, code="102", created_by=user_id)
            guest = GuestProfile(tenant_id=tenant_id, guest_type="individual", first_name="Ada", last_name="Guest", created_by=user_id)
            session.add_all([unit, unit2, guest])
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
            property_id, category_id, unit_id, unit2_id, guest_id = prop.id, category.id, unit.id, unit2.id, guest.id
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            no_context = await client.get("/api/v1/reservations")
            assert no_context.status_code == 401

            categories = await client.get("/api/v1/accommodation-categories", headers=headers)
            assert categories.status_code == 200
            assert len(categories.json()) == 1
            new_category = await client.post(
                "/api/v1/accommodation-categories",
                json={"property_id": str(property_id), "code": "SUITE", "name": "Suite", "category_type": "suite"},
                headers=headers,
            )
            assert new_category.status_code == 201
            duplicate_category = await client.post(
                "/api/v1/accommodation-categories",
                json={"property_id": str(property_id), "code": "SUITE", "name": "Suite", "category_type": "suite"},
                headers=headers,
            )
            assert duplicate_category.status_code == 409
            units = await client.get("/api/v1/accommodation-units", headers=headers)
            assert units.status_code == 200
            assert len(units.json()) == 2
            new_unit = await client.post(
                "/api/v1/accommodation-units",
                json={"property_id": str(property_id), "accommodation_category_id": new_category.json()["id"], "code": "201"},
                headers=headers,
            )
            assert new_unit.status_code == 201
            duplicate_unit = await client.post(
                "/api/v1/accommodation-units",
                json={"property_id": str(property_id), "accommodation_category_id": new_category.json()["id"], "code": "201"},
                headers=headers,
            )
            assert duplicate_unit.status_code == 409

            guest_api = await client.post(
                "/api/v1/guest-profiles",
                json={
                    "guest_type": "individual",
                    "first_name": "Bob",
                    "last_name": "Guest",
                    "email": "Bob@Example.com",
                    "phone": "+44 7700 900123",
                    "id_type": "passport",
                    "id_number": "Y999",
                    "date_of_birth": "1990-05-05",
                    "preferences": {"vip": True, "language": "English"},
                },
                headers=headers,
            )
            assert guest_api.status_code == 201
            bob_id = guest_api.json()["id"]
            assert guest_api.json()["email"] == "bob@example.com"
            assert guest_api.json()["preferences"]["vip"] is True
            duplicate_guest = await client.post(
                "/api/v1/guest-profiles",
                json={"guest_type": "individual", "first_name": "Bob", "last_name": "Guest", "id_type": "passport", "id_number": "Y999"},
                headers=headers,
            )
            assert duplicate_guest.status_code == 409
            guest_list = await client.get("/api/v1/guest-profiles", headers=headers)
            assert guest_list.status_code == 200
            assert len(guest_list.json()) == 2
            filtered_guests = await client.get("/api/v1/guest-profiles?q=bob", headers=headers)
            assert filtered_guests.status_code == 200
            assert [row["name"] for row in filtered_guests.json()] == ["Bob Guest"]
            duplicates = await client.get(
                "/api/v1/guest-profiles/duplicates?email=bob@example.com&phone=%2B44%20(7700)%20900123",
                headers=headers,
            )
            assert duplicates.status_code == 200
            assert duplicates.json()[0]["id"] == bob_id
            assert set(duplicates.json()[0]["match_reasons"]) == {"email", "phone"}
            no_duplicates = await client.get(
                f"/api/v1/guest-profiles/duplicates?email=bob@example.com&exclude_id={bob_id}", headers=headers
            )
            assert no_duplicates.status_code == 200
            assert no_duplicates.json() == []
            updated_guest = await client.patch(
                f"/api/v1/guest-profiles/{bob_id}",
                json={"phone": "+44 7700 900456", "preferences": {"vip": False, "notes": "Late checkout"}},
                headers=headers,
            )
            assert updated_guest.status_code == 200
            assert updated_guest.json()["phone"] == "+44 7700 900456"
            assert updated_guest.json()["preferences"] == {"vip": False, "notes": "Late checkout"}
            invalid_guest = await client.patch(
                f"/api/v1/guest-profiles/{bob_id}", json={"first_name": ""}, headers=headers
            )
            assert invalid_guest.status_code == 422
            missing_guest = await client.get(f"/api/v1/guest-profiles/{uuid.uuid4()}", headers=headers)
            assert missing_guest.status_code == 404
            bob_360 = await client.get(f"/api/v1/guest-profiles/{bob_id}", headers=headers)
            assert bob_360.status_code == 200
            assert bob_360.json()["profile"]["name"] == "Bob Guest"
            assert bob_360.json()["summary"]["reservations_count"] == 0
            assert bob_360.json()["folios"] == []

            plan = await client.post(
                "/api/v1/rate-plans",
                json={"property_id": str(property_id), "code": "FLEX", "name": "Flexible"},
                headers=headers,
            )
            assert plan.status_code == 201
            plan_id = plan.json()["id"]
            version1 = await client.post(
                f"/api/v1/rate-plans/{plan_id}/versions",
                json={"effective_from": "2027-01-01", "status": "active"},
                headers=headers,
            )
            assert version1.status_code == 201
            version2 = await client.post(
                f"/api/v1/rate-plans/{plan_id}/versions",
                json={"effective_from": "2027-02-01", "status": "active"},
                headers=headers,
            )
            assert version2.status_code == 409

            version_id = version1.json()["id"]
            rate = await client.post(
                f"/api/v1/rate-plan-versions/{version_id}/rates",
                json={"accommodation_category_id": str(category_id), "amount": "150.0000"},
                headers=headers,
            )
            assert rate.status_code == 201
            duplicate_rate = await client.post(
                f"/api/v1/rate-plan-versions/{version_id}/rates",
                json={"accommodation_category_id": str(category_id), "amount": "180.0000"},
                headers=headers,
            )
            assert duplicate_rate.status_code == 409
            quote = await client.get(
                f"/api/v1/rates/quote?property_id={property_id}&accommodation_category_id={category_id}&check_in=2027-01-05&check_out=2027-01-07",
                headers=headers,
            )
            assert quote.status_code == 200
            assert quote.json()["nightly_amount"] == "150.0000"
            assert quote.json()["total"] == "300.0000"
            no_rate = await client.get(
                f"/api/v1/rates/quote?property_id={property_id}&accommodation_category_id={uuid.uuid4()}&check_in=2027-01-05&check_out=2027-01-07",
                headers=headers,
            )
            assert no_rate.status_code == 404

            next_version = await client.post(
                f"/api/v1/rate-plans/{plan_id}/versions",
                json={"effective_from": "2027-02-01"},
                headers=headers,
            )
            assert next_version.status_code == 201
            activated = await client.post(
                f"/api/v1/rate-plan-versions/{next_version.json()['id']}/activate", headers=headers
            )
            assert activated.status_code == 200
            assert activated.json()["status"] == "active"
            expired = await client.get(f"/api/v1/rate-plan-versions/{version_id}/rates", headers=headers)
            assert expired.status_code == 200
            late_overlap = await client.post(
                f"/api/v1/rate-plans/{plan_id}/versions",
                json={"effective_from": "2027-01-15"},
                headers=headers,
            )
            overlap_activation = await client.post(
                f"/api/v1/rate-plan-versions/{late_overlap.json()['id']}/activate", headers=headers
            )
            assert overlap_activation.status_code == 409
            reactivate = await client.post(
                f"/api/v1/rate-plan-versions/{version_id}/activate", headers=headers
            )
            assert reactivate.status_code == 409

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

            detail = await client.get(f"/api/v1/reservations/{confirmed_id}", headers=headers)
            assert detail.status_code == 200
            assert detail.json()["status_code"] == "confirmed"
            missing = await client.get(f"/api/v1/reservations/{uuid.uuid4()}", headers=headers)
            assert missing.status_code == 404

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

            shifted = await client.put(
                f"/api/v1/reservations/{confirmed_id}",
                json={"check_in_date": "2027-02-10", "check_out_date": "2027-02-13", "accommodation_unit_id": str(unit2_id)},
                headers=headers,
            )
            assert shifted.status_code == 200
            blocker = await client.post(
                "/api/v1/reservations",
                json={
                    "property_id": str(property_id),
                    "guest_profile_id": str(guest_id),
                    "accommodation_category_id": str(category_id),
                    "accommodation_unit_id": str(unit2_id),
                    "status_code": "confirmed",
                    "check_in_date": "2027-02-20",
                    "check_out_date": "2027-02-22",
                    "base_amount": "100.0000",
                },
                headers=headers,
            )
            assert blocker.status_code == 201
            conflict_move = await client.put(
                f"/api/v1/reservations/{blocker.json()['id']}",
                json={"check_in_date": "2027-02-11", "check_out_date": "2027-02-14"},
                headers=headers,
            )
            assert conflict_move.status_code == 409

            checkin = await client.post(f"/api/v1/reservations/{confirmed_id}/check-in", json={}, headers=headers)
            assert checkin.status_code == 200
            assert checkin.json()["status_code"] == "checked_in"

            early_checkout = await client.post(f"/api/v1/reservations/{confirmed_id}/check-out", json={}, headers=headers)
            assert early_checkout.status_code == 409

            history = await client.get(f"/api/v1/reservations/{confirmed_id}/history", headers=headers)
            assert history.status_code == 200
            change_types = {row["change_type"] for row in history.json()}
            assert {"created", "dates_changed", "unit_changed", "status_changed"} <= change_types
            missing_history = await client.get(f"/api/v1/reservations/{uuid.uuid4()}/history", headers=headers)
            assert missing_history.status_code == 404

            async with tenant_session(tenant_id) as session:
                folio_id = (await session.execute(text("SELECT id FROM guests.folio"))).scalar_one()
                line_id = (await session.execute(text("SELECT id FROM guests.folio_line"))).scalar_one()

            folio_list = await client.get("/api/v1/folios", headers=headers)
            assert folio_list.status_code == 200
            assert len(folio_list.json()) == 1
            assert folio_list.json()[0]["guest_name"] == "Ada Guest"
            assert folio_list.json()[0]["balance"] == "300.0000"
            folio_resp = await client.get(f"/api/v1/folios/{folio_id}", headers=headers)
            assert folio_resp.status_code == 200
            assert folio_resp.json()["balance"] == "300.0000"
            assert folio_resp.json()["guest_name"] == "Ada Guest"
            assert folio_resp.json()["lines"][0]["description"].startswith("Room charge")

            deposit_resp = await client.post(
                f"/api/v1/folios/{folio_id}/deposits",
                json={"amount": "50.0000", "method": "cash", "reference": "DEP-1"},
                headers=headers,
            )
            assert deposit_resp.status_code == 201
            assert deposit_resp.json()["status"] == "held"
            assert deposit_resp.json()["deposit_policy_code"] == "STD"
            deposit_id = deposit_resp.json()["id"]
            applied_deposit = await client.post(f"/api/v1/deposits/{deposit_id}/apply", headers=headers)
            assert applied_deposit.status_code == 200, applied_deposit.text
            assert applied_deposit.json()["status"] == "applied"
            applied_again = await client.post(f"/api/v1/deposits/{deposit_id}/apply", headers=headers)
            assert applied_again.status_code == 409
            after_deposit = await client.get(f"/api/v1/folios/{folio_id}", headers=headers)
            assert after_deposit.json()["balance"] == "250.0000"
            assert len(after_deposit.json()["deposits"]) == 1

            async with tenant_session(tenant_id) as session:
                extra = FolioLine(
                    tenant_id=tenant_id,
                    property_id=property_id,
                    folio_id=folio_id,
                    idempotency_key="extra-1",
                    line_type="extra_charge",
                    source_module="manual",
                    description="Minibar",
                    quantity=Decimal("1.0000"),
                    unit_amount=Decimal("10.0000"),
                    amount=Decimal("10.0000"),
                    created_by=user_id,
                )
                session.add(extra)
                await session.flush()
                extra_id = extra.id

            voided = await client.post(f"/api/v1/folios/{folio_id}/lines/{extra_id}/void", headers=headers)
            assert voided.status_code == 201
            assert voided.json()["amount"] == "-10.0000"
            void_again = await client.post(f"/api/v1/folios/{folio_id}/lines/{extra_id}/void", headers=headers)
            assert void_again.status_code == 409
            after_void = await client.get(f"/api/v1/folios/{folio_id}", headers=headers)
            assert after_void.json()["balance"] == "250.0000"

            payment = await client.post(
                f"/api/v1/folios/{folio_id}/payments",
                json={
                    "method": "cash",
                    "amount": "100.0000",
                    "idempotency_key": "pay-1",
                    "allocations": [{"folio_line_id": str(line_id), "amount": "100.0000"}],
                },
                headers=headers,
            )
            assert payment.status_code == 201
            assert payment.json()["balance"] == "150.0000"
            payment_id = payment.json()["payment_id"]

            replay = await client.post(
                f"/api/v1/folios/{folio_id}/payments",
                json={
                    "method": "cash",
                    "amount": "100.0000",
                    "idempotency_key": "pay-1",
                    "allocations": [{"folio_line_id": str(line_id), "amount": "100.0000"}],
                },
                headers=headers,
            )
            assert replay.status_code == 201
            assert replay.json()["payment_id"] == payment_id
            assert replay.json()["balance"] == "150.0000"

            over = await client.post(
                f"/api/v1/folios/{folio_id}/payments",
                json={
                    "method": "cash",
                    "amount": "500.0000",
                    "idempotency_key": "pay-2",
                    "allocations": [{"folio_line_id": str(line_id), "amount": "500.0000"}],
                },
                headers=headers,
            )
            assert over.status_code == 409

            settle = await client.post(
                f"/api/v1/folios/{folio_id}/payments",
                json={
                    "method": "cash",
                    "amount": "150.0000",
                    "idempotency_key": "pay-settle",
                    "allocations": [{"folio_line_id": str(line_id), "amount": "150.0000"}],
                },
                headers=headers,
            )
            assert settle.status_code == 201
            assert settle.json()["balance"] == "0.0000"

            checkout = await client.post(f"/api/v1/reservations/{confirmed_id}/check-out", json={}, headers=headers)
            assert checkout.status_code == 200
            assert checkout.json()["status_code"] == "checked_out"

            late_cancel = await client.post(f"/api/v1/reservations/{confirmed_id}/cancel", json={}, headers=headers)
            assert late_cancel.status_code == 409

            block = await client.post(
                "/api/v1/availability-blocks",
                json={
                    "property_id": str(property_id),
                    "accommodation_unit_id": str(unit2_id),
                    "start_date": "2027-03-10",
                    "end_date": "2027-03-12",
                    "reason": "maintenance",
                },
                headers=headers,
            )
            assert block.status_code == 201
            block_id = block.json()["id"]
            blocked_booking = await client.post(
                "/api/v1/reservations",
                json={
                    "property_id": str(property_id),
                    "guest_profile_id": str(guest_id),
                    "accommodation_category_id": str(category_id),
                    "accommodation_unit_id": str(unit2_id),
                    "status_code": "confirmed",
                    "check_in_date": "2027-03-11",
                    "check_out_date": "2027-03-13",
                    "base_amount": "100.0000",
                },
                headers=headers,
            )
            assert blocked_booking.status_code == 409
            released = await client.post(f"/api/v1/availability-blocks/{block_id}/release", headers=headers)
            assert released.status_code == 200
            assert released.json()["status"] == "released"
            blocks = await client.get("/api/v1/availability-blocks", headers=headers)
            assert blocks.status_code == 200
            assert blocks.json()[0]["status"] == "released"

            no_show = await client.post(f"/api/v1/reservations/{tentative_id}/no-show", json={"reason": "did not arrive"}, headers=headers)
            assert no_show.status_code == 200
            assert no_show.json()["status_code"] == "no_show"
            no_show_twice = await client.post(f"/api/v1/reservations/{tentative_id}/no-show", json={}, headers=headers)
            assert no_show_twice.status_code == 409

            listing = await client.get("/api/v1/reservations", headers=headers)
            assert listing.status_code == 200
            assert len(listing.json()) == 3

            async with tenant_session(tenant_id) as session:
                payment_id = (await session.execute(text("SELECT id FROM guests.folio_payment ORDER BY paid_at LIMIT 1"))).scalar_one()

            refund = await client.post(
                f"/api/v1/folios/{folio_id}/refunds",
                json={"payment_id": str(payment_id), "amount": "50.0000", "reason": "Service recovery"},
                headers=headers,
            )
            assert refund.status_code == 201
            refund_id = refund.json()["id"]
            assert refund.json()["status"] == "pending"
            too_much = await client.post(
                f"/api/v1/folios/{folio_id}/refunds",
                json={"payment_id": str(payment_id), "amount": "9999.0000", "reason": "Too much"},
                headers=headers,
            )
            assert too_much.status_code == 409
            approved = await client.post(f"/api/v1/refunds/{refund_id}/approve", json={"approve": True}, headers=headers)
            assert approved.status_code == 200
            assert approved.json()["status"] == "approved"
            processed = await client.post(
                f"/api/v1/refunds/{refund_id}/process", json={"finance_reference": "FIN-REF-1"}, headers=headers
            )
            assert processed.status_code == 200
            assert processed.json()["status"] == "processed"
            again = await client.post(
                f"/api/v1/refunds/{refund_id}/process", json={"finance_reference": "FIN-REF-1"}, headers=headers
            )
            assert again.status_code == 409

            guest_360 = await client.get(f"/api/v1/guest-profiles/{guest_id}", headers=headers)
            assert guest_360.status_code == 200
            aggregate = guest_360.json()
            assert aggregate["profile"]["name"] == "Ada Guest"
            assert aggregate["can_view_folios"] is True
            assert aggregate["summary"]["completed_stays"] == 1
            assert aggregate["summary"]["upcoming_stays"] == 1
            assert aggregate["summary"]["open_folios"] == 0
            assert aggregate["folios"][0]["code"].startswith("FOL-")
            assert aggregate["folios"][0]["status"] == "closed"
            assert aggregate["refunds"][0]["status"] == "processed"
            assert aggregate["refunds"][0]["folio_code"] == aggregate["folios"][0]["code"]
            assert aggregate["summary"]["processed_refunds_total"] == "50.0000"
            assert len(aggregate["reservations"]) == 3
            assert len(aggregate["deposits"]) == 1

        async with tenant_session(tenant_id) as session:
            folio = (await session.execute(text("SELECT status, closed_at, legal_entity_id, accounting_book_id FROM guests.folio"))).one()
            assert folio.status == "closed"
            assert folio.closed_at is not None
            line = (await session.execute(text("SELECT line_type, amount, idempotency_key FROM guests.folio_line WHERE line_type = 'room_charge'"))).one()
            assert line.line_type == "room_charge"
            assert line.amount == Decimal("300.0000")
            assert line.idempotency_key.startswith("reservation:")
            events = (await session.execute(text("SELECT event_type FROM integrations.outbox_event ORDER BY event_type"))).scalars().all()
            assert events == [
                "reservation.checked_in",
                "reservation.checked_out",
                "reservation.confirmed",
                "reservation.confirmed",
                "reservation.dates_changed",
                "reservation.no_show",
                "reservation.unit_changed",
            ]
            changes = (await session.execute(text("SELECT count(*) FROM pms.reservation_change"))).scalar_one()
            assert changes == 8
            nights = (await session.execute(text("SELECT count(*) FROM pms.reservation_nightly_rate"))).scalar_one()
            assert nights == 7
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (Refund, SensitiveActionApproval, Deposit, PaymentAllocation, FolioPayment, FolioLine, Folio):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            for model in (ReservationChange, ReservationNightlyRate, Reservation, OutboxEvent, GuestProfile):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            from app.models.pms_reservation import AvailabilityBlock

            await session.execute(delete(AvailabilityBlock).where(AvailabilityBlock.tenant_id == tenant_id))
            for model in (Rate, RatePlanVersion, RatePlan):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(PropertyLegalEntity).where(PropertyLegalEntity.tenant_id == tenant_id))
            await session.execute(delete(AccountingBook).where(AccountingBook.tenant_id == tenant_id))
            await session.execute(delete(DepositPolicy).where(DepositPolicy.tenant_id == tenant_id))
            await session.execute(delete(LegalEntity).where(LegalEntity.tenant_id == tenant_id))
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
