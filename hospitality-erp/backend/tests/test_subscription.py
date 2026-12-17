"""Integration test: subscriptions, fees and change history with RLS.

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
from app.models.platform import Module, Plan
from app.models.tenancy import Subscription, SubscriptionChange, SubscriptionModule, SubscriptionPropertyFee, Tenant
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
        session.add(Tenant(id=t1, code=f"sub-one-{suffix}", name="Sub One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"sub-two-{suffix}", name="Sub Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"sub-{suffix}@example.com", display_name="Sub User"))
        plan = Plan(code=f"plan-{suffix}", name="Plan", billing_interval="monthly")
        module = Module(code=f"mod-{suffix}", name="Module")
        session.add_all([plan, module])
        await session.commit()
        plan_id, module_id = plan.id, module.id

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            p1 = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(p1)
            await session.flush()
            p1_id = p1.id
        async with tenant_session(t2) as session:
            org2 = Organization(tenant_id=t2, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org2)
            await session.flush()
            p2 = Property(tenant_id=t2, organization_id=org2.id, code="P2", name="P2", property_type="hotel", created_by=u1)
            session.add(p2)
            await session.flush()
            p2_id = p2.id

        async with tenant_session(t1) as session:
            sub = Subscription(
                tenant_id=t1,
                plan_id=plan_id,
                status="trial",
                billing_interval="monthly",
                base_amount=Decimal("100.0000"),
                currency_code="EUR",
                start_date=date(2026, 12, 1),
                created_by=u1,
            )
            session.add(sub)
            await session.flush()
            session.add(
                SubscriptionPropertyFee(
                    tenant_id=t1, subscription_id=sub.id, property_id=p1_id, amount=Decimal("25.0000"), effective_from=date(2026, 12, 1)
                )
            )
            session.add(
                SubscriptionModule(tenant_id=t1, subscription_id=sub.id, module_id=module_id, enabled_at=datetime.now(timezone.utc))
            )
            session.add(
                SubscriptionChange(
                    tenant_id=t1,
                    subscription_id=sub.id,
                    change_type="plan_change",
                    to_value={"plan": "plan"},
                    effective_at=datetime.now(timezone.utc),
                )
            )

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    Subscription(
                        tenant_id=t1,
                        plan_id=plan_id,
                        status="active",
                        billing_interval="monthly",
                        base_amount=Decimal("1.0000"),
                        currency_code="EUR",
                        start_date=date(2026, 12, 2),
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                sub_id = (await session.execute(text("SELECT id FROM tenancy.subscription"))).scalar_one()
                session.add(
                    SubscriptionPropertyFee(
                        tenant_id=t1,
                        subscription_id=sub_id,
                        property_id=p2_id,
                        amount=Decimal("1.0000"),
                        effective_from=date(2026, 12, 2),
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            counts = (await session.execute(text("SELECT count(*) FROM tenancy.subscription"))).scalar_one()
            assert counts == 1
            modules = (await session.execute(text("SELECT count(*) FROM tenancy.subscription_module"))).scalar_one()
            assert modules == 1
            changes = (await session.execute(text("SELECT count(*) FROM tenancy.subscription_change"))).scalar_one()
            assert changes == 1

        async with tenant_session(t2) as session:
            counts = (await session.execute(text("SELECT count(*) FROM tenancy.subscription"))).scalar_one()
            assert counts == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (SubscriptionChange, SubscriptionModule, SubscriptionPropertyFee, Subscription):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
                await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(Plan).where(Plan.id == plan_id))
            await session.execute(delete(Module).where(Module.id == module_id))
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


def test_subscription_structure() -> None:
    asyncio.run(_run())
