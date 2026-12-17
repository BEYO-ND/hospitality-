"""Branch coverage for the restaurant and subscription services.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.models.billing import BillingPeriod, SaasInvoice, SaasInvoiceLine, UsageRate, UsageSummary
from app.models.identity import User
from app.models.integrations import OutboxEvent
from app.models.organization import Organization, Property
from app.models.platform import Module, Plan, UsageMetric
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
from app.models.tenancy import Subscription, SubscriptionChange, SubscriptionModule, SubscriptionPropertyFee, Tenant
from app.services import restaurant as restaurant_service
from app.services import subscription as subscription_service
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
        session.add(Tenant(id=tenant_id, code=f"brn-{suffix}", name="Branches", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"brn-{suffix}@example.com", display_name="Branch User"))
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
            item = MenuItem(tenant_id=tenant_id, property_id=prop.id, outlet_id=outlet.id, code="SOUP", name="Soup", item_type="food", created_by=user_id)
            unprice_item = MenuItem(tenant_id=tenant_id, property_id=prop.id, outlet_id=outlet.id, code="NORATE", name="No rate", item_type="food", created_by=user_id)
            session.add_all([menu, item, unprice_item])
            await session.flush()
            session.add(
                MenuItemPrice(tenant_id=tenant_id, property_id=prop.id, outlet_id=outlet.id, menu_item_id=item.id, menu_id=menu.id, amount=Decimal("8.0000"), effective_from=date(2026, 1, 1))
            )
            property_id, outlet_id, item_id, unprice_id = prop.id, outlet.id, item.id, unprice_item.id

        async with tenant_session(tenant_id) as session:
            order = await restaurant_service.create_order(
                session, tenant_id=tenant_id, property_id=property_id, outlet_id=outlet_id,
                order_type="dine_in", customer_type="external_customer", created_by=user_id,
            )
            # Submit without lines.
            with pytest.raises(restaurant_service.OrderError):
                await restaurant_service.submit_order(session, order_id=order.id)
            # No active price.
            with pytest.raises(restaurant_service.OrderError):
                await restaurant_service.add_order_line(
                    session, order=order, menu_item_id=unprice_id, quantity=Decimal("1"), idempotency_key="x1"
                )
            await restaurant_service.add_order_line(
                session, order=order, menu_item_id=item_id, quantity=Decimal("2"), idempotency_key="x2"
            )
            # Complete before submitting.
            with pytest.raises(restaurant_service.InvalidStatus):
                await restaurant_service.complete_order(session, order_id=order.id)
            await restaurant_service.submit_order(session, order_id=order.id)
            # Lines cannot be added after submit.
            with pytest.raises(restaurant_service.InvalidStatus):
                await restaurant_service.add_order_line(
                    session, order=order, menu_item_id=item_id, quantity=Decimal("1"), idempotency_key="x3"
                )
            ticket_line = (
                await session.execute(text("SELECT id FROM restaurant.kitchen_ticket_line"))
            ).scalar_one()
            await restaurant_service.record_prepared(session, ticket_line_id=ticket_line, prepared_quantity=Decimal("1"))
            order_status = (await session.execute(text("SELECT status_code FROM restaurant.sales_order"))).scalar_one()
            assert order_status == "in_kitchen"
            await restaurant_service.record_prepared(session, ticket_line_id=ticket_line, prepared_quantity=Decimal("2"))
            order_status = (await session.execute(text("SELECT status_code FROM restaurant.sales_order"))).scalar_one()
            assert order_status == "ready"
            completed = await restaurant_service.complete_order(session, order_id=order.id)
            assert completed.status_code == "completed"
            with pytest.raises(restaurant_service.InvalidStatus):
                await restaurant_service.cancel_order(session, order_id=order.id)

        async with tenant_session(tenant_id) as session:
            order = await restaurant_service.create_order(
                session, tenant_id=tenant_id, property_id=property_id, outlet_id=outlet_id,
                order_type="takeaway", customer_type="external_customer", created_by=user_id,
            )
            cancelled = await restaurant_service.cancel_order(session, order_id=order.id)
            assert cancelled.status_code == "cancelled"
            with pytest.raises(restaurant_service.InvalidStatus):
                await restaurant_service.submit_order(session, order_id=order.id)

        async with tenant_session(tenant_id) as session:
            subscription = await subscription_service.create_subscription(
                session, tenant_id=tenant_id, plan_id=plan_id, billing_interval="monthly",
                base_amount=Decimal("100.0000"), currency_code="EUR", start_date=date(2026, 12, 1), created_by=user_id,
            )
            listed = await subscription_service.list_subscriptions(session)
            assert len(listed) == 1
            with pytest.raises(subscription_service.SubscriptionError):
                await subscription_service.apply_change(
                    session, subscription_id=subscription.id, change_type="plan_change", to_value={}, approved_by=user_id
                )
            with pytest.raises(subscription_service.SubscriptionError):
                await subscription_service.apply_change(
                    session, subscription_id=subscription.id, change_type="nonsense", to_value={}, approved_by=user_id
                )
            with pytest.raises(subscription_service.SubscriptionError):
                await subscription_service.apply_change(
                    session, subscription_id=subscription.id, change_type="status_change", to_value={"status": "bogus"}, approved_by=user_id
                )
            await subscription_service.apply_change(
                session, subscription_id=subscription.id, change_type="status_change", to_value={"status": "active"}, approved_by=user_id
            )
            await subscription_service.apply_change(
                session, subscription_id=subscription.id, change_type="module_toggle",
                to_value={"module_id": str(module_id), "is_enabled": True, "fee_amount": "20.0000"}, approved_by=user_id,
            )
            await subscription_service.apply_change(
                session, subscription_id=subscription.id, change_type="module_toggle",
                to_value={"module_id": str(module_id), "is_enabled": False}, approved_by=user_id,
            )
            disabled = (await session.execute(text("SELECT is_enabled, disabled_at FROM tenancy.subscription_module"))).one()
            assert disabled.is_enabled is False
            assert disabled.disabled_at is not None
            await subscription_service.apply_change(
                session, subscription_id=subscription.id, change_type="property_add",
                to_value={"property_id": str(property_id), "amount": "10.0000"}, approved_by=user_id,
            )
            await subscription_service.apply_change(
                session, subscription_id=subscription.id, change_type="property_remove",
                to_value={"property_id": str(property_id)}, approved_by=user_id,
            )
            fee_state = (await session.execute(text("SELECT effective_to FROM tenancy.subscription_property_fee"))).scalar_one()
            assert fee_state is not None
            changes = (await session.execute(text("SELECT count(*) FROM tenancy.subscription_change"))).scalar_one()
            assert changes == 5
            sub_id = subscription.id

        async with tenant_session(tenant_id) as session:
            period = BillingPeriod(tenant_id=tenant_id, year=2027, month=1, created_by=user_id)
            session.add(period)
            await session.flush()
            rate = UsageRate(
                tenant_id=tenant_id, metric_id=metric_id, unit_price_amount=Decimal("5.0000"),
                effective_from=date(2026, 1, 1), created_by=user_id,
            )
            session.add(rate)
            await session.flush()
            session.add(
                UsageSummary(
                    tenant_id=tenant_id, billing_period_id=period.id, metric_id=metric_id, usage_rate_id=rate.id,
                    event_count=1, quantity=Decimal("1.0000"), unit="event", rate_snapshot=Decimal("5.0000"),
                    amount=Decimal("5.0000"), status="finalized", finalized_at=datetime.now(timezone.utc),
                )
            )
            period_id = period.id

        async with tenant_session(tenant_id) as session:
            invoice = await subscription_service.issue_invoice(
                session, billing_period_id=period_id, subscription_id=sub_id, created_by=user_id, tax_rate=Decimal("0.1")
            )
            assert invoice.total_amount == Decimal("115.5000")
            with pytest.raises(subscription_service.SubscriptionError):
                await subscription_service.issue_invoice(
                    session, billing_period_id=period_id, subscription_id=sub_id, created_by=user_id
                )

        async with tenant_session(tenant_id) as session:
            await session.execute(text("UPDATE billing.billing_period SET status = 'closed', closed_at = now(), closed_by = :u"), {"u": user_id})
        async with tenant_session(tenant_id) as session:
            with pytest.raises(subscription_service.SubscriptionError):
                await subscription_service.issue_invoice(
                    session, billing_period_id=period_id, subscription_id=sub_id, created_by=user_id
                )
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (
                SaasInvoiceLine, SaasInvoice, UsageSummary, UsageRate, BillingPeriod,
                SubscriptionModule, SubscriptionPropertyFee, SubscriptionChange, Subscription,
                KitchenTicketLine, KitchenTicket, OrderLine, SalesOrder, OutboxEvent, MenuItemPrice, MenuItem, Menu, Outlet,
            ):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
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


def test_service_branch_coverage() -> None:
    asyncio.run(_run())
