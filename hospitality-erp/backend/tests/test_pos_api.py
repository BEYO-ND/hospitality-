"""POS API: terminal -> shift -> sale -> payment -> refund -> close.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timezone

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.identity import (
    Permission,
    Role,
    RolePermission,
    TenantMembership,
    TenantMembershipRole,
    User,
    UserCredential,
    UserSession,
)
from app.models.pos import (
    PosCashMovement,
    PosPayment,
    PosReceipt,
    PosRefund,
    PosRefundLine,
    PosSale,
    PosSaleLine,
    PosShift,
    PosTerminal,
)
from app.models.tenancy import Tenant
from app.services.auth import hash_password
from app.services.modules import module_code_for
from app.tenant_context import tenant_session

POS_PERMISSIONS = [
    "pos.terminal.manage",
    "pos.sale.read",
    "pos.shift.open",
    "pos.shift.close",
    "pos.sale.create",
    "pos.discount.apply",
    "pos.payment.take",
    "pos.refund.request",
    "pos.refund.approve",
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
    outsider_id = uuid.uuid4()
    limited_id = uuid.uuid4()
    approver_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"posapi-{suffix}", name="POS API", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"posapi-{suffix}@example.com", display_name="POS API User"))
        session.add(User(id=outsider_id, email=f"posapi-out-{suffix}@example.com", display_name="Outsider"))
        session.add(User(id=limited_id, email=f"posapi-limited-{suffix}@example.com", display_name="Limited"))
        for account in (user_id, outsider_id):
            session.add(
                UserCredential(
                    user_id=account,
                    password_hash=hash_password("secret-password"),
                    password_changed_at=datetime.now(timezone.utc),
                )
            )
        session.add(User(id=approver_id, email=f"posapi-approver-{suffix}@example.com", display_name="POS Approver"))
        permission_ids = []
        for code in POS_PERMISSIONS:
            existing = (
                await session.execute(text("SELECT id FROM identity.permission WHERE code = :c"), {"c": code})
            ).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code=module_code_for(code))
                session.add(row)
                await session.flush()
                existing = row.id
            permission_ids.append(existing)
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            role = Role(tenant_id=tenant_id, code="pos-clerk", name="POS Clerk", created_by=user_id)
            membership = TenantMembership(tenant_id=tenant_id, user_id=user_id, status="active", created_by=user_id)
            session.add_all([role, membership])
            await session.flush()
            for permission_id in permission_ids:
                session.add(
                    RolePermission(tenant_id=tenant_id, role_id=role.id, permission_id=permission_id, created_by=user_id)
                )
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=membership.id,
                    role_id=role.id,
                    assigned_by=user_id,
                    assigned_at=datetime.now(timezone.utc),
                )
            )
            membership_id = membership.id
            limited_membership = TenantMembership(
                tenant_id=tenant_id, user_id=limited_id, status="active", created_by=user_id
            )
            session.add(limited_membership)
            await session.flush()
            limited_membership_id = limited_membership.id
            approver_membership = TenantMembership(
                tenant_id=tenant_id, user_id=approver_id, status="active", created_by=user_id
            )
            session.add(approver_membership)
            await session.flush()
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=approver_membership.id,
                    role_id=role.id,
                    assigned_by=user_id,
                    assigned_at=datetime.now(timezone.utc),
                )
            )
            approver_membership_id = approver_membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            anonymous = await client.get("/api/v1/pos/terminals")
            assert anonymous.status_code == 401
            denied = await client.post(
                "/api/v1/pos/sales",
                json={"terminal_id": str(uuid.uuid4()), "shift_id": str(uuid.uuid4()), "property_id": str(uuid.uuid4())},
                headers={"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(limited_membership_id)},
            )
            assert denied.status_code == 403

            terminal = await client.post(
                "/api/v1/pos/terminals",
                json={"property_id": str(uuid.uuid4()), "code": "T1", "name": "Front till"},
                headers=headers,
            )
            assert terminal.status_code == 201, terminal.text
            terminal_id = terminal.json()["id"]

            roles = await client.post("/api/v1/pos/roles", headers=headers)
            assert roles.status_code == 201, roles.text
            assert {row["code"] for row in roles.json()} == {"pos-cashier", "pos-supervisor", "pos-manager"}
            again_roles = await client.post("/api/v1/pos/roles", headers=headers)
            assert [row["id"] for row in again_roles.json()] == [row["id"] for row in roles.json()]
            pairing = await client.post(f"/api/v1/pos/terminals/{terminal_id}/pairing-token", headers=headers)
            assert pairing.status_code == 200, pairing.text
            pairing_token = pairing.json()["pairing_token"]

            bad_pairing = await client.post(
                "/api/v1/pos/sessions",
                json={"pairing_token": "not-a-token", "email": f"posapi-{suffix}@example.com", "password": "secret-password"},
            )
            assert bad_pairing.status_code == 401

            bad_password = await client.post(
                "/api/v1/pos/sessions",
                json={"pairing_token": pairing_token, "email": f"posapi-{suffix}@example.com", "password": "wrong"},
            )
            assert bad_password.status_code == 401

            no_membership = await client.post(
                "/api/v1/pos/sessions",
                json={"pairing_token": pairing_token, "email": f"posapi-out-{suffix}@example.com", "password": "secret-password"},
            )
            assert no_membership.status_code == 403

            cashier = await client.post(
                "/api/v1/pos/sessions",
                json={"pairing_token": pairing_token, "email": f"posapi-{suffix}@example.com", "password": "secret-password"},
            )
            assert cashier.status_code == 200, cashier.text
            assert cashier.json()["tenant_id"] == str(tenant_id)
            assert cashier.json()["membership_id"] == str(membership_id)

            async with tenant_session(tenant_id) as session:
                lifetime = (
                    await session.execute(text("SELECT max(expires_at - created_at) FROM identity.user_session"))
                ).scalar_one()
                assert lifetime.total_seconds() <= 4 * 3600 + 5

            listed = await client.get("/api/v1/pos/terminals", headers=headers)
            assert [row["code"] for row in listed.json()] == ["T1"]
            assert listed.json()[0]["open_shift_id"] is None
            products = await client.get("/api/v1/pos/products", headers=headers)
            assert products.status_code == 200
            assert products.json() == []

            shift = await client.post(
                f"/api/v1/pos/terminals/{terminal_id}/shifts", json={"opening_float": "50"}, headers=headers
            )
            assert shift.status_code == 201, shift.text
            shift_id = shift.json()["id"]
            with_shift = await client.get("/api/v1/pos/terminals", headers=headers)
            assert with_shift.json()[0]["open_shift_id"] == shift_id
            duplicate_shift = await client.post(
                f"/api/v1/pos/terminals/{terminal_id}/shifts", json={}, headers=headers
            )
            assert duplicate_shift.status_code == 409

            sale = await client.post(
                "/api/v1/pos/sales",
                json={"terminal_id": terminal_id, "shift_id": shift_id, "property_id": str(uuid.uuid4())},
                headers=headers,
            )
            assert sale.status_code == 201, sale.text
            sale_id = sale.json()["id"]

            line = await client.post(
                f"/api/v1/pos/sales/{sale_id}/lines",
                json={
                    "description": "Espresso",
                    "quantity": "2",
                    "unit_price": "3.50",
                    "idempotency_key": "line-1",
                },
                headers=headers,
            )
            assert line.status_code == 201, line.text
            repeat = await client.post(
                f"/api/v1/pos/sales/{sale_id}/lines",
                json={
                    "description": "Ignored",
                    "quantity": "1",
                    "unit_price": "9",
                    "idempotency_key": "line-1",
                },
                headers=headers,
            )
            assert repeat.json()["id"] == line.json()["id"]

            discounted = await client.post(
                f"/api/v1/pos/sales/{sale_id}/discount", json={"discount_amount": "1"}, headers=headers
            )
            assert discounted.status_code == 200
            assert discounted.json()["total_amount"] == "6.0000"

            payment = await client.post(
                f"/api/v1/pos/sales/{sale_id}/payments",
                json={"method": "cash", "amount": "6", "idempotency_key": "pay-1"},
                headers=headers,
            )
            assert payment.status_code == 201, payment.text

            history = await client.get("/api/v1/pos/sales", headers=headers)
            assert history.status_code == 200
            assert any(row["id"] == sale_id for row in history.json())
            receipt = await client.get(f"/api/v1/pos/sales/{sale_id}/receipt", headers=headers)
            assert receipt.status_code == 200
            assert receipt.json()["lines"]
            reprint = await client.post(
                f"/api/v1/pos/receipts/{receipt.json()['receipt_id']}/reprint", headers=headers
            )
            assert reprint.status_code == 200, reprint.text
            assert reprint.json()["printed_count"] == 1

            detail = await client.get(f"/api/v1/pos/sales/{sale_id}", headers=headers)
            assert detail.status_code == 200
            assert detail.json()["status"] == "completed"
            assert len(detail.json()["lines"]) == 1
            assert len(detail.json()["payments"]) == 1

            refund = await client.post(
                f"/api/v1/pos/sales/{sale_id}/refunds",
                json={"amount": "2", "reason": "Guest complaint"},
                headers=headers,
            )
            assert refund.status_code == 201, refund.text
            self_approval = await client.post(
                f"/api/v1/pos/refunds/{refund.json()['id']}/decide", json={"approve": True}, headers=headers
            )
            assert self_approval.status_code == 409
            approver_headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(approver_membership_id)}
            decided = await client.post(
                f"/api/v1/pos/refunds/{refund.json()['id']}/decide",
                json={"approve": True},
                headers=approver_headers,
            )
            assert decided.status_code == 200
            assert decided.json()["status"] == "processed"

            summary = await client.get(f"/api/v1/pos/shifts/{shift_id}", headers=headers)
            assert summary.status_code == 200
            assert summary.json()["cash_payments"] == "6.0000"

            movement = await client.post(
                f"/api/v1/pos/shifts/{shift_id}/cash-movements",
                json={"movement_type": "in", "amount": "5", "reason": "Float top-up"},
                headers=headers,
            )
            assert movement.status_code == 201, movement.text

            closed = await client.post(
                f"/api/v1/pos/shifts/{shift_id}/close", json={"counted_cash": "57"}, headers=headers
            )
            assert closed.status_code == 200, closed.text
            assert closed.json()["expected_cash"] == "61.0000"
            assert closed.json()["cash_variance"] == "-4.0000"

            report = await client.get(f"/api/v1/pos/shifts/{shift_id}/report?kind=z", headers=headers)
            assert report.status_code == 200, report.text
            assert report.json()["kind"] == "Z"
            assert report.json()["payment_total"] == "6.0000"
            invalid_report = await client.get(f"/api/v1/pos/shifts/{shift_id}/report?kind=q", headers=headers)
            assert invalid_report.status_code == 422
    finally:
        async with get_session_factory()() as session:
            await session.execute(text("ALTER TABLE audit.platform_audit_log NO FORCE ROW LEVEL SECURITY"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(text("DELETE FROM audit.platform_audit_log WHERE tenant_id = :t"), {"t": tenant_id})
            await session.execute(text("ALTER TABLE audit.platform_audit_log ENABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log FORCE ROW LEVEL SECURITY"))
            await session.commit()
        async with tenant_session(tenant_id) as session:
            for model in (PosCashMovement, PosRefundLine, PosRefund, PosReceipt, PosPayment, PosSaleLine, PosSale, PosShift, PosTerminal):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with tenant_session(tenant_id) as session:
            await session.execute(delete(UserSession).where(UserSession.tenant_id == tenant_id))
            for model in (TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(
                delete(UserCredential).where(UserCredential.user_id.in_([user_id, approver_id, outsider_id]))
            )
            await session.execute(
                delete(User).where(User.id.in_([user_id, approver_id, outsider_id, limited_id]))
            )
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_pos_api() -> None:
    asyncio.run(_run())
