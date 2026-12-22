"""POS service layer: shift, sale, payment, void and refund rules.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import delete, text

import app.models.guests  # noqa: F401 - resolves POS cross-module FKs
import app.models.pms  # noqa: F401
import app.models.pms_reservation  # noqa: F401
import app.models.restaurant  # noqa: F401
from app.db import get_engine, get_session_factory
from app.models.identity import User
from app.models.pos import (
    HeldSale,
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
from app.services import pos
from app.tenant_context import tenant_session

TENANT_TABLES = (
    HeldSale,
    PosCashMovement,
    PosRefundLine,
    PosRefund,
    PosReceipt,
    PosPayment,
    PosSaleLine,
    PosSale,
    PosShift,
    PosTerminal,
)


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
    manager_id = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=tenant_id, code=f"possvc-{suffix}", name="POS Service", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"possvc-{suffix}@example.com", display_name="POS User"))
        session.add(User(id=manager_id, email=f"possvc-manager-{suffix}@example.com", display_name="POS Manager"))
        await session.commit()

    try:
        async with tenant_session(tenant_id) as session:
            terminal = PosTerminal(
                tenant_id=tenant_id, property_id=uuid.uuid4(), code="T1", name="Till", created_by=user_id
            )
            session.add(terminal)
            await session.flush()
            terminal_id = terminal.id
            shift = await pos.open_shift(session, terminal_id=terminal_id, opened_by=user_id, opening_float=100)
            shift_id = shift.id

        with pytest.raises(pos.PosError, match="already has an open shift"):
            async with tenant_session(tenant_id) as session:
                await pos.open_shift(session, terminal_id=terminal_id, opened_by=user_id)

        async with tenant_session(tenant_id) as session:
            sale = await pos.open_sale(
                session, terminal_id=terminal_id, shift_id=shift_id, property_id=uuid.uuid4(), created_by=user_id
            )
            sale_id = sale.id
            line = await pos.add_line(
                session,
                sale_id=sale_id,
                description="Espresso",
                quantity=2,
                unit_price=Decimal("3.50"),
                idempotency_key="line-1",
            )
            first_line_id = line.id
            duplicate = await pos.add_line(
                session,
                sale_id=sale_id,
                description="Ignored retry",
                quantity=1,
                unit_price=Decimal("9"),
                idempotency_key="line-1",
            )
            assert duplicate.id == line.id
            assert sale.subtotal_amount == Decimal("7.0000")

            discounted = await pos.apply_discount(
                session, sale_id=sale_id, discount_amount=Decimal("1"), created_by=user_id
            )
            assert discounted.total_amount == Decimal("6.0000")

            first = await pos.take_payment(
                session,
                sale_id=sale_id,
                method="cash",
                amount=Decimal("3"),
                idempotency_key="pay-1",
                created_by=user_id,
            )
            assert sale.status == "held"
            assert first.payment_seq == 1
            second = await pos.take_payment(
                session,
                sale_id=sale_id,
                method="cash",
                amount=Decimal("3"),
                idempotency_key="pay-2",
                created_by=user_id,
            )
            assert second.payment_seq == 2
            assert sale.status == "completed"
            assert sale.completed_at is not None

        async with tenant_session(tenant_id) as session:
            receipt_id = (await session.execute(text("SELECT id FROM pos.receipt"))).scalar_one()
            payload = await pos.reprint_receipt(session, receipt_id)
            assert payload["printed_count"] == 1
            assert len(payload["lines"]) == 1
            assert payload["payments"]

        with pytest.raises(pos.PosError, match="exceeds the outstanding"):
            async with tenant_session(tenant_id) as session:
                other = await pos.open_sale(
                    session, terminal_id=terminal_id, shift_id=shift_id, property_id=uuid.uuid4(), created_by=user_id
                )
                await pos.add_line(
                    session,
                    sale_id=other.id,
                    description="Tea",
                    quantity=1,
                    unit_price=Decimal("5"),
                    idempotency_key="line-2",
                )
                await pos.take_payment(
                    session,
                    sale_id=other.id,
                    method="card",
                    amount=Decimal("10"),
                    idempotency_key="pay-3",
                    created_by=user_id,
                )

        with pytest.raises(pos.PosError, match="between 0 and the subtotal"):
            async with tenant_session(tenant_id) as session:
                other = await pos.open_sale(
                    session, terminal_id=terminal_id, shift_id=shift_id, property_id=uuid.uuid4(), created_by=user_id
                )
                await pos.add_line(
                    session,
                    sale_id=other.id,
                    description="Tea",
                    quantity=1,
                    unit_price=Decimal("5"),
                    idempotency_key="line-3",
                )
                await pos.apply_discount(
                    session, sale_id=other.id, discount_amount=Decimal("99"), created_by=user_id
                )

        async with tenant_session(tenant_id) as session:
            await pos.record_cash_movement(
                session,
                shift_id=shift_id,
                movement_type="in",
                amount=Decimal("10"),
                reason="Float top-up",
                created_by=user_id,
            )
            await pos.record_cash_movement(
                session,
                shift_id=shift_id,
                movement_type="drop",
                amount=Decimal("5"),
                reason="Safe drop",
                created_by=user_id,
            )
            summary = await pos.shift_summary(session, shift_id)
            assert summary["cash_payments"] == "6.0000"
            assert summary["cash_in"] == "10.0000"
            assert summary["cash_out"] == "5.0000"
            assert summary["expected_cash"] == "111.0000"

        with pytest.raises(pos.PosError, match="closed shift"):
            async with tenant_session(tenant_id) as session:
                await pos.shift_report(session, shift_id, kind="z")

        async with tenant_session(tenant_id) as session:
            closed = await pos.close_shift(session, shift_id=shift_id, closed_by=user_id, counted_cash=Decimal("105"))
            assert closed.expected_cash == Decimal("111.0000")
            assert closed.cash_variance == Decimal("-6.0000")
            assert closed.status == "closed"

        async with tenant_session(tenant_id) as session:
            report = await pos.shift_report(session, shift_id, kind="z")
            assert report["kind"] == "Z"
            assert report["sales_count"] == 1
            assert report["payments"]["cash"]["amount"] == "6.0000"
            assert report["payment_total"] == "6.0000"
            assert report["cash_in"] == "10.0000"
            assert report["cash_variance"] == "-6.0000"
            assert (await pos.shift_report(session, shift_id, kind="x"))["kind"] == "X"

        with pytest.raises(pos.PosError, match="open shift"):
            async with tenant_session(tenant_id) as session:
                await pos.record_cash_movement(
                    session,
                    shift_id=shift_id,
                    movement_type="in",
                    amount=Decimal("1"),
                    reason="Too late",
                    created_by=user_id,
                )

        with pytest.raises(pos.PosError, match="already closed"):
            async with tenant_session(tenant_id) as session:
                await pos.close_shift(session, shift_id=shift_id, closed_by=user_id, counted_cash=Decimal("1"))

        async with tenant_session(tenant_id) as session:
            shift2 = await pos.open_shift(session, terminal_id=terminal_id, opened_by=user_id)
            shift2_id = shift2.id
            sale2 = await pos.open_sale(
                session, terminal_id=terminal_id, shift_id=shift2.id, property_id=uuid.uuid4(), created_by=user_id
            )
            sale2_id = sale2.id
            voided = await pos.void_sale(session, sale_id=sale2_id, voided_by=user_id, reason="mistake")
            assert voided.status == "voided"
            assert voided.voided_at is not None

            exclusive = await pos.open_sale(
                session,
                terminal_id=terminal_id,
                shift_id=shift2.id,
                property_id=uuid.uuid4(),
                created_by=user_id,
            )
            await pos.add_line(
                session,
                sale_id=exclusive.id,
                description="Tax exclusive",
                quantity=1,
                unit_price=Decimal("10"),
                tax_amount=Decimal("1.50"),
                idempotency_key="tax-exclusive",
            )
            assert exclusive.subtotal_amount == Decimal("10.0000")
            assert exclusive.tax_amount == Decimal("1.5000")
            assert exclusive.total_amount == Decimal("11.5000")

            inclusive = await pos.open_sale(
                session,
                terminal_id=terminal_id,
                shift_id=shift2.id,
                property_id=uuid.uuid4(),
                created_by=user_id,
                tax_inclusive=True,
            )
            await pos.add_line(
                session,
                sale_id=inclusive.id,
                description="Tax inclusive",
                quantity=1,
                unit_price=Decimal("10"),
                tax_amount=Decimal("1.50"),
                idempotency_key="tax-inclusive",
            )
            assert inclusive.subtotal_amount == Decimal("8.5000")
            assert inclusive.tax_amount == Decimal("1.5000")
            assert inclusive.total_amount == Decimal("10.0000")

        with pytest.raises(pos.PosError, match="already voided"):
            async with tenant_session(tenant_id) as session:
                await pos.void_sale(session, sale_id=sale2_id, voided_by=user_id)

        with pytest.raises(pos.PosError, match="Refund the payments"):
            async with tenant_session(tenant_id) as session:
                await pos.void_sale(session, sale_id=sale_id, voided_by=user_id)

        async with tenant_session(tenant_id) as session:
            refund = await pos.create_refund(
                session,
                sale_id=sale_id,
                reason="Guest complaint",
                created_by=user_id,
                receipt_id=receipt_id,
                lines=[{"sale_line_id": first_line_id, "quantity": Decimal("1")}],
            )
            assert refund.amount == Decimal("3.5000")
            assert refund.receipt_id == receipt_id
            refund_id = refund.id
            with pytest.raises(pos.PosError, match="different user"):
                await pos.decide_refund(session, refund_id=refund_id, approved_by=refund.created_by, approve=True)
            processed = await pos.decide_refund(session, refund_id=refund_id, approved_by=manager_id, approve=True)
            assert processed.status == "processed"
            assert processed.processed_at is not None

        with pytest.raises(pos.PosError, match="already decided"):
            async with tenant_session(tenant_id) as session:
                await pos.decide_refund(session, refund_id=refund_id, approved_by=manager_id, approve=False)

        async with tenant_session(tenant_id) as session:
            actions = (
                await session.execute(text("SELECT action_code FROM audit.platform_audit_log ORDER BY performed_at"))
            ).scalars().all()
            for expected in ("pos.sale.discount", "pos.sale.voided", "pos.refund.requested", "pos.refund.approved"):
                assert expected in actions, expected

        with pytest.raises(pos.PosError, match="sold quantity"):
            async with tenant_session(tenant_id) as session:
                await pos.create_refund(
                    session,
                    sale_id=sale_id,
                    reason="Again",
                    created_by=user_id,
                    lines=[{"sale_line_id": first_line_id, "quantity": Decimal("2")}],
                )

        with pytest.raises(pos.PosError, match="exceeds the refundable"):
            async with tenant_session(tenant_id) as session:
                await pos.create_refund(
                    session, sale_id=sale_id, amount=Decimal("99"), reason="Too much", created_by=user_id
                )

        async with tenant_session(tenant_id) as session:
            adjusted = await pos.open_sale(
                session, terminal_id=terminal_id, shift_id=shift2_id, property_id=uuid.uuid4(), created_by=user_id
            )
            await pos.add_line(
                session,
                sale_id=adjusted.id,
                description="Meal",
                quantity=1,
                unit_price=Decimal("20"),
                idempotency_key="tip-line",
            )
            await pos.apply_adjustments(
                session, sale_id=adjusted.id, tip_amount=Decimal("2"), service_charge_amount=Decimal("3")
            )
            assert adjusted.tip_amount == Decimal("2.0000")
            assert adjusted.service_charge_amount == Decimal("3.0000")
            assert adjusted.total_amount == Decimal("25.0000")
            assert adjusted.tip_distribution == "pooled"
            assert adjusted.service_charge_distribution == "house"

        with pytest.raises(pos.PosError, match="negative"):
            async with tenant_session(tenant_id) as session:
                await pos.apply_adjustments(session, sale_id=adjusted.id, tip_amount=Decimal("-1"))

        with pytest.raises(pos.PosError, match="guest folio"):
            async with tenant_session(tenant_id) as session:
                room_sale = await pos.open_sale(
                    session, terminal_id=terminal_id, shift_id=shift2_id, property_id=uuid.uuid4(), created_by=user_id
                )
                await pos.add_line(
                    session,
                    sale_id=room_sale.id,
                    description="Room service",
                    quantity=1,
                    unit_price=Decimal("5"),
                    idempotency_key="room-line",
                )
                await pos.take_payment(
                    session,
                    sale_id=room_sale.id,
                    method="room_charge",
                    amount=Decimal("5"),
                    idempotency_key="room-pay",
                    created_by=user_id,
                )
        async with tenant_session(tenant_id) as session:
            terminal2 = PosTerminal(
                tenant_id=tenant_id, property_id=uuid.uuid4(), code="T2", name="Second till", created_by=user_id
            )
            session.add(terminal2)
            await session.flush()
            shift3 = await pos.open_shift(session, terminal_id=terminal2.id, opened_by=user_id)
            parked = await pos.open_sale(
                session, terminal_id=terminal_id, shift_id=shift2_id, property_id=uuid.uuid4(), created_by=user_id
            )
            await pos.add_line(
                session,
                sale_id=parked.id,
                description="Parked",
                quantity=1,
                unit_price=Decimal("4"),
                idempotency_key="park-line",
            )
            held = await pos.hold_sale(session, sale_id=parked.id, label="Table 4", held_by=user_id)
            listed = await pos.list_held_sales(session, terminal_id=terminal_id)
            assert [row["held_sale_id"] for row in listed] == [str(held.id)]
            resumed = await pos.resume_sale(
                session, held_sale_id=held.id, terminal_id=terminal2.id, shift_id=shift3.id
            )
            assert resumed.terminal_id == terminal2.id
            assert resumed.shift_id == shift3.id
            assert await pos.list_held_sales(session) == []
            with pytest.raises(pos.PosError, match="already resumed"):
                await pos.resume_sale(
                    session, held_sale_id=held.id, terminal_id=terminal2.id, shift_id=shift3.id
                )

    finally:
        async with tenant_session(tenant_id) as session:
            for model in TENANT_TABLES:
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(text("ALTER TABLE audit.platform_audit_log NO FORCE ROW LEVEL SECURITY"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(text("DELETE FROM audit.platform_audit_log WHERE tenant_id = :t"), {"t": tenant_id})
            await session.execute(text("ALTER TABLE audit.platform_audit_log ENABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log FORCE ROW LEVEL SECURITY"))
            await session.execute(delete(User).where(User.id.in_([user_id, manager_id])))
            await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_pos_service() -> None:
    asyncio.run(_run())
