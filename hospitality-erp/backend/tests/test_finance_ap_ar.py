"""Integration test: AP/AR invoices, payments and bank reconciliation.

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
from app.models.finance import (
    AccountingBook,
    ApInvoice,
    BankAccount,
    BankReconciliation,
    FinancialPeriod,
    Payment,
    PaymentAllocation,
)
from app.models.identity import User
from app.models.organization import LegalEntity, Organization, Property
from app.models.procurement import Supplier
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
        session.add(Tenant(id=t1, code=f"apa-one-{suffix}", name="APA One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"apa-two-{suffix}", name="APA Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"apa-{suffix}@example.com", display_name="APA User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            entity = LegalEntity(tenant_id=t1, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=u1)
            supplier = Supplier(tenant_id=t1, code="SUP", name="Supplier", supplier_type="goods", created_by=u1)
            session.add_all([entity, supplier])
            await session.flush()
            book = AccountingBook(tenant_id=t1, legal_entity_id=entity.id, code="MAIN", name="Main", book_type="operational", created_by=u1)
            session.add(book)
            await session.flush()
            period = FinancialPeriod(
                tenant_id=t1,
                accounting_book_id=book.id,
                year=2026,
                month=12,
                start_date=date(2026, 12, 1),
                end_date=date(2026, 12, 31),
            )
            session.add(period)
            await session.flush()
            bank = BankAccount(tenant_id=t1, legal_entity_id=entity.id, bank_name="Bank", account_number_masked="****1234", account_type="checking", created_by=u1)
            session.add(bank)
            await session.flush()
            ap = ApInvoice(
                tenant_id=t1,
                property_id=uuid.uuid4(),
                legal_entity_id=entity.id,
                accounting_book_id=book.id,
                supplier_id=supplier.id,
                invoice_number="AP-1",
                invoice_date=date(2026, 12, 17),
                total_amount=Decimal("100.0000"),
                balance_amount=Decimal("100.0000"),
                created_by=u1,
            )
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add(prop)
            await session.flush()
            ap.property_id = prop.id
            session.add(ap)
            await session.flush()
            payment = Payment(
                tenant_id=t1,
                payment_type="ap",
                direction="outbound",
                legal_entity_id=entity.id,
                bank_account_id=bank.id,
                supplier_id=supplier.id,
                accounting_book_id=book.id,
                amount=Decimal("100.0000"),
                paid_at=datetime.now(timezone.utc),
                status="approved",
                source_module="procurement",
                idempotency_key="pay-1",
                created_by=u1,
            )
            session.add(payment)
            await session.flush()
            session.add(
                PaymentAllocation(
                    tenant_id=t1,
                    payment_id=payment.id,
                    ap_invoice_id=ap.id,
                    amount=Decimal("100.0000"),
                    allocated_at=datetime.now(timezone.utc),
                    created_by=u1,
                )
            )
            session.add(
                BankReconciliation(
                    tenant_id=t1,
                    bank_account_id=bank.id,
                    financial_period_id=period.id,
                    statement_date=date(2026, 12, 31),
                    statement_balance=Decimal("1000.0000"),
                    book_balance=Decimal("1000.0000"),
                    difference_amount=Decimal("0.0000"),
                    created_by=u1,
                )
            )
            payment_id, ap_id, bank_id = payment.id, ap.id, bank.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    PaymentAllocation(
                        tenant_id=t1,
                        payment_id=payment_id,
                        amount=Decimal("1.0000"),
                        allocated_at=datetime.now(timezone.utc),
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    PaymentAllocation(
                        tenant_id=t1,
                        payment_id=payment_id,
                        ap_invoice_id=ap_id,
                        ar_invoice_id=uuid.uuid4(),
                        amount=Decimal("1.0000"),
                        allocated_at=datetime.now(timezone.utc),
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    BankReconciliation(
                        tenant_id=t1,
                        bank_account_id=bank_id,
                        financial_period_id=period.id,
                        statement_date=date(2026, 12, 30),
                        statement_balance=Decimal("100.0000"),
                        book_balance=Decimal("90.0000"),
                        difference_amount=Decimal("5.0000"),
                        created_by=u1,
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            allocations = (await session.execute(text("SELECT count(*) FROM finance.payment_allocation"))).scalar_one()
            assert allocations == 1
            reconciliations = (await session.execute(text("SELECT count(*) FROM finance.bank_reconciliation"))).scalar_one()
            assert reconciliations == 1

        async with tenant_session(t2) as session:
            payments = (await session.execute(text("SELECT count(*) FROM finance.payment"))).scalar_one()
            assert payments == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (PaymentAllocation, BankReconciliation, Payment, BankAccount, ApInvoice):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(delete(Supplier).where(Supplier.tenant_id == tenant_id))
                await session.execute(delete(FinancialPeriod).where(FinancialPeriod.tenant_id == tenant_id))
                await session.execute(delete(AccountingBook).where(AccountingBook.tenant_id == tenant_id))
                await session.execute(delete(Property).where(Property.tenant_id == tenant_id))
                await session.execute(delete(LegalEntity).where(LegalEntity.tenant_id == tenant_id))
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


def test_finance_ap_ar_payments() -> None:
    asyncio.run(_run())
