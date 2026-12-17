"""Integration test: journals, posting, balance and immutability triggers.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.db import get_engine, get_session_factory
from app.models.finance import Account, AccountingBook, FinancialPeriod, JournalEntry, JournalLine
from app.models.identity import User
from app.models.organization import LegalEntity, Organization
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
        session.add(Tenant(id=t1, code=f"jrn-one-{suffix}", name="Jrn One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"jrn-two-{suffix}", name="Jrn Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"jrn-{suffix}@example.com", display_name="Jrn User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            entity = LegalEntity(tenant_id=t1, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=u1)
            session.add(entity)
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
            cash = Account(tenant_id=t1, code="1100", name="Cash", account_type="asset", created_by=u1)
            revenue = Account(tenant_id=t1, code="4000", name="Revenue", account_type="revenue", created_by=u1)
            session.add_all([period, cash, revenue])
            await session.flush()
            entry = JournalEntry(
                tenant_id=t1,
                accounting_book_id=book.id,
                financial_period_id=period.id,
                journal_number="JE-1",
                posting_date=date(2026, 12, 17),
                source_module="manual",
                idempotency_key="je-1",
                created_by=u1,
            )
            session.add(entry)
            await session.flush()
            session.add_all(
                [
                    JournalLine(tenant_id=t1, accounting_book_id=book.id, journal_entry_id=entry.id, line_no=1, account_id=cash.id, debit_amount=Decimal("100.0000")),
                    JournalLine(tenant_id=t1, accounting_book_id=book.id, journal_entry_id=entry.id, line_no=2, account_id=revenue.id, credit_amount=Decimal("100.0000")),
                ]
            )
            entry_id, book_id, period_id, cash_id, revenue_id = entry.id, book.id, period.id, cash.id, revenue.id

        async with tenant_session(t1) as session:
            await session.execute(
                text("UPDATE finance.journal_entry SET status = 'posted', posted_by = :u, posted_at = now() WHERE id = :id"),
                {"u": u1, "id": entry_id},
            )

        with pytest.raises(DBAPIError):
            async with tenant_session(t1) as session:
                bad = JournalEntry(
                    tenant_id=t1,
                    accounting_book_id=book_id,
                    financial_period_id=period_id,
                    journal_number="JE-2",
                    posting_date=date(2026, 12, 17),
                    source_module="manual",
                    idempotency_key="je-2",
                    created_by=u1,
                )
                session.add(bad)
                await session.flush()
                session.add_all(
                    [
                        JournalLine(tenant_id=t1, accounting_book_id=book_id, journal_entry_id=bad.id, line_no=1, account_id=cash_id, debit_amount=Decimal("100.0000")),
                        JournalLine(tenant_id=t1, accounting_book_id=book_id, journal_entry_id=bad.id, line_no=2, account_id=revenue_id, credit_amount=Decimal("90.0000")),
                    ]
                )
                await session.execute(
                    text("UPDATE finance.journal_entry SET status = 'posted', posted_by = :u, posted_at = now() WHERE id = :id"),
                    {"u": u1, "id": bad.id},
                )

        with pytest.raises(DBAPIError):
            async with tenant_session(t1) as session:
                await session.execute(text("UPDATE finance.journal_entry SET description = 'changed' WHERE id = :id"), {"id": entry_id})

        with pytest.raises(DBAPIError):
            async with tenant_session(t1) as session:
                await session.execute(text("UPDATE finance.journal_line SET debit_amount = 50 WHERE journal_entry_id = :id"), {"id": entry_id})

        with pytest.raises(DBAPIError):
            async with tenant_session(t1) as session:
                await session.execute(text("DELETE FROM finance.journal_line WHERE journal_entry_id = :id"), {"id": entry_id})

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                draft = JournalEntry(
                    tenant_id=t1,
                    accounting_book_id=book_id,
                    financial_period_id=period_id,
                    journal_number="JE-3",
                    posting_date=date(2026, 12, 17),
                    source_module="manual",
                    idempotency_key="je-3",
                    created_by=u1,
                )
                session.add(draft)
                await session.flush()
                session.add(
                    JournalLine(
                        tenant_id=t1,
                        accounting_book_id=book_id,
                        journal_entry_id=draft.id,
                        line_no=1,
                        account_id=cash_id,
                        debit_amount=Decimal("10.0000"),
                        credit_amount=Decimal("10.0000"),
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            await session.execute(text("UPDATE finance.journal_entry SET status = 'reversed' WHERE id = :id"), {"id": entry_id})
            status = (await session.execute(text("SELECT status FROM finance.journal_entry WHERE id = :id"), {"id": entry_id})).scalar_one()
            assert status == "reversed"

        async with tenant_session(t2) as session:
            entries = (await session.execute(text("SELECT count(*) FROM finance.journal_entry"))).scalar_one()
            assert entries == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                # The ledger is immutable by design; test cleanup temporarily disables the guard
                # (transactional DDL as table owner) so no test rows remain.
                await session.execute(text("ALTER TABLE finance.journal_entry DISABLE TRIGGER trg_journal_entry_immutable"))
                await session.execute(text("ALTER TABLE finance.journal_line DISABLE TRIGGER trg_journal_line_immutable"))
                for model in (JournalLine, JournalEntry, Account, FinancialPeriod, AccountingBook):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
                await session.execute(text("ALTER TABLE finance.journal_entry ENABLE TRIGGER trg_journal_entry_immutable"))
                await session.execute(text("ALTER TABLE finance.journal_line ENABLE TRIGGER trg_journal_line_immutable"))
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


def test_finance_journals() -> None:
    asyncio.run(_run())
