"""POS foundation: tenant isolation, shift/payment/receipt constraints.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

import app.models.guests  # noqa: F401 - resolves POS cross-module FKs
import app.models.pms  # noqa: F401
import app.models.pms_reservation  # noqa: F401
import app.models.restaurant  # noqa: F401
from app.db import get_engine, get_session_factory
from app.models.identity import User
from app.models.pos import (
    HeldSale,
    PosPayment,
    PosReceipt,
    PosRefund,
    PosSale,
    PosSaleLine,
    PosShift,
    PosTerminal,
)
from app.models.tenancy import Tenant
from app.tenant_context import tenant_session

TENANT_TABLES = (HeldSale, PosRefund, PosReceipt, PosPayment, PosSaleLine, PosSale, PosShift, PosTerminal)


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
    user_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    async with get_session_factory()() as session:
        session.add(Tenant(id=t1, code=f"pos-one-{suffix}", name="POS One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"pos-two-{suffix}", name="POS Two", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"pos-{suffix}@example.com", display_name="POS User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            terminal = PosTerminal(
                tenant_id=t1, property_id=uuid.uuid4(), code="T1", name="Front till", created_by=user_id
            )
            session.add(terminal)
            await session.flush()
            shift = PosShift(tenant_id=t1, terminal_id=terminal.id, opened_by=user_id, created_by=user_id)
            session.add(shift)
            await session.flush()
            sale = PosSale(
                tenant_id=t1,
                property_id=terminal.property_id,
                terminal_id=terminal.id,
                shift_id=shift.id,
                sale_number="S-0001",
                held_at=now,
                created_by=user_id,
            )
            session.add(sale)
            await session.flush()
            session.add(
                PosSaleLine(
                    tenant_id=t1,
                    sale_id=sale.id,
                    line_no=1,
                    idempotency_key="line-1",
                    description="Espresso",
                    quantity=Decimal("2"),
                    unit_price=Decimal("3.50"),
                    line_total=Decimal("7.00"),
                )
            )
            session.add(
                PosPayment(
                    tenant_id=t1,
                    sale_id=sale.id,
                    payment_seq=1,
                    method="cash",
                    amount=Decimal("7.00"),
                    idempotency_key="pay-1",
                    paid_at=now,
                    created_by=user_id,
                )
            )
            session.add(
                PosReceipt(
                    tenant_id=t1, sale_id=sale.id, receipt_number="R-0001", issued_at=now
                )
            )
            session.add(
                HeldSale(
                    tenant_id=t1, sale_id=sale.id, terminal_id=terminal.id, label="Table 1", held_by=user_id
                )
            )
            terminal_id, shift_id, sale_id = terminal.id, shift.id, sale.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(PosShift(tenant_id=t1, terminal_id=terminal_id, opened_by=user_id, created_by=user_id))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(PosReceipt(tenant_id=t1, sale_id=sale_id, receipt_number="R-0002", issued_at=now))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    PosPayment(
                        tenant_id=t1,
                        sale_id=sale_id,
                        payment_seq=2,
                        method="cash",
                        amount=Decimal("0"),
                        idempotency_key="pay-zero",
                        paid_at=now,
                        created_by=user_id,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    PosSaleLine(
                        tenant_id=t1,
                        sale_id=sale_id,
                        line_no=2,
                        idempotency_key="line-1",
                        description="Duplicate key",
                        quantity=Decimal("1"),
                        unit_price=Decimal("1"),
                        line_total=Decimal("1"),
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            session.add(
                PosRefund(
                    tenant_id=t1, sale_id=sale_id, reason="No payment", amount=Decimal("1"), created_by=user_id
                )
            )
            await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    PosRefund(
                        tenant_id=t1,
                        sale_id=sale_id,
                        payment_id=uuid.uuid4(),
                        reason="Unknown payment",
                        amount=Decimal("1"),
                        created_by=user_id,
                    )
                )
                await session.flush()

        async with tenant_session(t2) as session:
            for model in TENANT_TABLES:
                count = (await session.execute(text(f"SELECT count(*) FROM pos.{model.__tablename__}"))).scalar_one()
                assert count == 0, model.__tablename__

        async with tenant_session(t1) as session:
            closed = await session.get(PosShift, shift_id)
            closed.status = "closed"
            closed.closed_at = now + timedelta(hours=1)
            closed.counted_cash = Decimal("7.00")
            await session.flush()
            session.add(PosShift(tenant_id=t1, terminal_id=terminal_id, opened_by=user_id, created_by=user_id))
            await session.flush()
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in TENANT_TABLES:
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
        async with get_session_factory()() as session:
            await session.execute(delete(User).where(User.id == user_id))
            await session.execute(delete(Tenant).where(Tenant.id.in_([t1, t2])))
            await session.commit()


async def _run() -> None:
    try:
        if not await _db_available():
            pytest.skip("PostgreSQL is not reachable")
        await _scenario()
    finally:
        await get_engine().dispose()


def test_pos_foundation() -> None:
    asyncio.run(_run())
