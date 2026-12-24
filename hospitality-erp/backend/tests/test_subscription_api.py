"""API tests for subscriptions and SaaS invoice issuance.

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
from app.models.billing import BillingPeriod, SaasInvoice, SaasInvoiceLine, UsageRate, UsageSummary
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.organization import Organization, Property
from app.models.platform import Module, Plan, UsageMetric
from app.models.tenancy import Subscription, SubscriptionChange, SubscriptionModule, SubscriptionPropertyFee, Tenant
from app.services.modules import module_code_for
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "platform.subscription.read",
    "platform.subscription.manage",
    "platform.subscription.change",
    "platform.billing.issue",
    "platform.billing.read",
    "platform.billing.manage",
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
        session.add(Tenant(id=tenant_id, code=f"subapi-{suffix}", name="Subscription API", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"subapi-{suffix}@example.com", display_name="Subscription User"))
        permission_ids = []
        for code in PERMISSION_CODES:
            existing = (await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code=module_code_for("platform"))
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
            role = Role(tenant_id=tenant_id, code="platform", name="Platform", created_by=user_id)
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
            property_id = prop.id
            membership_id = membership.id

        async with get_session_factory()() as session:
            plan = Plan(code=f"plan-{suffix}", name="Plan", billing_interval="monthly")
            module = Module(code=f"mod-{suffix}", name="Module")
            session.add_all([plan, module])
            await session.flush()
            metric_id = (
                await session.execute(text("SELECT id FROM platform.usage_metric WHERE event_type = 'reservation.confirmed'"))
            ).scalar_one_or_none()
            created_metric = metric_id is None
            if created_metric:
                metric = UsageMetric(code=f"metric-{suffix}", name="Metric", event_type="reservation.confirmed", unit="event")
                session.add(metric)
                await session.flush()
                metric_id = metric.id
            await session.commit()
            plan_id, module_id = plan.id, module.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            subscription = await client.post(
                "/api/v1/subscriptions",
                json={"plan_id": str(plan_id), "billing_interval": "monthly", "base_amount": "200.0000", "currency_code": "EUR", "start_date": "2026-12-01"},
                headers=headers,
            )
            assert subscription.status_code == 201
            subscription_id = subscription.json()["id"]

            module_change = await client.post(
                f"/api/v1/subscriptions/{subscription_id}/changes",
                json={"change_type": "module_toggle", "to_value": {"module_id": str(module_id), "is_enabled": True, "fee_amount": "20.0000"}},
                headers=headers,
            )
            assert module_change.status_code == 201
            property_change = await client.post(
                f"/api/v1/subscriptions/{subscription_id}/changes",
                json={"change_type": "property_add", "to_value": {"property_id": str(property_id), "amount": "10.0000"}},
                headers=headers,
            )
            assert property_change.status_code == 201
            plan_change = await client.post(
                f"/api/v1/subscriptions/{subscription_id}/changes",
                json={"change_type": "plan_change", "to_value": {"plan_id": str(plan_id), "base_amount": "200.0000"}},
                headers=headers,
            )
            assert plan_change.status_code == 201

            async with tenant_session(tenant_id) as session:
                period = BillingPeriod(tenant_id=tenant_id, year=2026, month=12, created_by=user_id)
                session.add(period)
                await session.flush()
                rate = UsageRate(
                    tenant_id=tenant_id,
                    metric_id=metric_id,
                    unit_price_amount=Decimal("5.0000"),
                    effective_from=date(2026, 1, 1),
                    created_by=user_id,
                )
                session.add(rate)
                await session.flush()
                session.add(
                    UsageSummary(
                        tenant_id=tenant_id,
                        billing_period_id=period.id,
                        metric_id=metric_id,
                        usage_rate_id=rate.id,
                        event_count=1,
                        quantity=Decimal("1.0000"),
                        unit="event",
                        rate_snapshot=Decimal("5.0000"),
                        amount=Decimal("5.0000"),
                        status="finalized",
                        finalized_at=datetime.now(timezone.utc),
                    )
                )
                period_id = period.id

            invoice = await client.post(
                f"/api/v1/billing-periods/{period_id}/invoice",
                json={"subscription_id": subscription_id, "tax_rate": "0.100000"},
                headers=headers,
            )
            assert invoice.status_code == 201
            assert invoice.json()["subtotal"] == "235.0000"
            assert invoice.json()["tax"] == "23.5000"
            assert invoice.json()["total"] == "258.5000"

            duplicate = await client.post(
                f"/api/v1/billing-periods/{period_id}/invoice",
                json={"subscription_id": subscription_id, "tax_rate": "0.100000"},
                headers=headers,
            )
            assert duplicate.status_code == 409

            listing = await client.get("/api/v1/subscriptions", headers=headers)
            assert listing.status_code == 200
            assert len(listing.json()) == 1
            assert listing.json()[0]["plan_name"] == "Plan"
            assert listing.json()[0]["plan_code"] == f"plan-{suffix}"

            plans = await client.get("/api/v1/billing/plans", headers=headers)
            assert plans.status_code == 200
            assert any(p["name"] == "Plan" and p["billing_interval"] == "monthly" for p in plans.json())
            modules = await client.get("/api/v1/billing/modules", headers=headers)
            assert modules.status_code == 200
            assert any(m["name"] == "Module" and m["code"] == f"mod-{suffix}" for m in modules.json())

            rate = await client.post(
                "/api/v1/usage-rates",
                json={"metric_id": str(metric_id), "unit_price_amount": "2.0000", "effective_from": "2026-06-01"},
                headers=headers,
            )
            assert rate.status_code == 201
            duplicate_rate = await client.post(
                "/api/v1/usage-rates",
                json={"metric_id": str(metric_id), "unit_price_amount": "3.0000", "effective_from": "2026-06-01"},
                headers=headers,
            )
            assert duplicate_rate.status_code == 409
            rates = await client.get("/api/v1/usage-rates", headers=headers)
            assert len(rates.json()) == 2
            metrics = await client.get("/api/v1/usage-metrics", headers=headers)
            assert len(metrics.json()) >= 1

            new_period = await client.post("/api/v1/billing-periods", json={"year": 2027, "month": 1}, headers=headers)
            assert new_period.status_code == 201
            new_period_id = new_period.json()["id"]
            duplicate_period = await client.post("/api/v1/billing-periods", json={"year": 2027, "month": 1}, headers=headers)
            assert duplicate_period.status_code == 409
            close_open = await client.post(f"/api/v1/billing-periods/{new_period_id}/close", headers=headers)
            assert close_open.status_code == 409
            locked = await client.post(f"/api/v1/billing-periods/{new_period_id}/lock", headers=headers)
            assert locked.status_code == 200
            assert locked.json()["status"] == "locked"
            lock_again = await client.post(f"/api/v1/billing-periods/{new_period_id}/lock", headers=headers)
            assert lock_again.status_code == 409
            closed = await client.post(f"/api/v1/billing-periods/{new_period_id}/close", headers=headers)
            assert closed.status_code == 200
            assert closed.json()["status"] == "closed"
            invoice_closed = await client.post(
                f"/api/v1/billing-periods/{new_period_id}/invoice",
                json={"subscription_id": subscription_id},
                headers=headers,
            )
            assert invoice_closed.status_code == 409
            periods = await client.get("/api/v1/billing-periods", headers=headers)
            assert len(periods.json()) == 2

        async with tenant_session(tenant_id) as session:
            changes = (await session.execute(text("SELECT count(*) FROM tenancy.subscription_change"))).scalar_one()
            assert changes == 3
            lines = (await session.execute(text("SELECT count(*) FROM billing.saas_invoice_line"))).scalar_one()
            assert lines == 4
            summary_status = (await session.execute(text("SELECT status FROM billing.usage_summary"))).scalar_one()
            assert summary_status == "billed"
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (
                SaasInvoiceLine,
                SaasInvoice,
                UsageSummary,
                UsageRate,
                BillingPeriod,
                SubscriptionModule,
                SubscriptionPropertyFee,
                SubscriptionChange,
                Subscription,
            ):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
            for model in (TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(Plan).where(Plan.id == plan_id))
            await session.execute(delete(Module).where(Module.id == module_id))
            if created_metric:
                await session.execute(delete(UsageMetric).where(UsageMetric.id == metric_id))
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


def test_subscription_and_invoice_api() -> None:
    asyncio.run(_run())
