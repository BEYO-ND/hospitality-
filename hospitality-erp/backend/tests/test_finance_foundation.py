"""Integration test: finance foundation.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db import get_engine, get_session_factory
from app.models.finance import (
    Account,
    AccountingBook,
    CostCenter,
    DepositPolicy,
    FinancialPeriod,
    TaxCode,
    TaxComponent,
    TaxRule,
)
from app.models.identity import User
from app.models.organization import LegalEntity, Organization, Property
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
        session.add(Tenant(id=t1, code=f"fin-one-{suffix}", name="Fin One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"fin-two-{suffix}", name="Fin Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"fin-{suffix}@example.com", display_name="Fin User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
            session.add(org)
            await session.flush()
            entity = LegalEntity(tenant_id=t1, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=u1)
            prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="P1", property_type="hotel", created_by=u1)
            session.add_all([entity, prop])
            await session.flush()
            book = AccountingBook(tenant_id=t1, legal_entity_id=entity.id, code="MAIN", name="Main", book_type="operational", created_by=u1)
            session.add(book)
            await session.flush()
            session.add(
                FinancialPeriod(
                    tenant_id=t1,
                    accounting_book_id=book.id,
                    year=2026,
                    month=12,
                    start_date=date(2026, 12, 1),
                    end_date=date(2026, 12, 31),
                )
            )
            parent = Account(tenant_id=t1, code="1000", name="Assets", account_type="asset", created_by=u1)
            session.add(parent)
            await session.flush()
            session.add(Account(tenant_id=t1, parent_account_id=parent.id, code="1100", name="Cash", account_type="asset", created_by=u1))
            session.add(CostCenter(tenant_id=t1, property_id=prop.id, code="FO", name="Front Office"))
            session.add(DepositPolicy(tenant_id=t1, code="STD", name="Standard", recognition_rule="customer_deposit_liability", is_liability=True))
            tax = TaxCode(tenant_id=t1, code="VAT", name="VAT")
            session.add(tax)
            await session.flush()
            rule = TaxRule(tenant_id=t1, tax_code_id=tax.id, rate=Decimal("0.100000"), calculation_order=1, effective_from=date(2026, 1, 1))
            session.add(rule)
            await session.flush()
            session.add(
                TaxComponent(tenant_id=t1, tax_rule_id=rule.id, component_tax_code_id=tax.id, calculation_order=1)
            )
            book_id, _parent_id, tax_id, _rule_id = book.id, parent.id, tax.id, rule.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    FinancialPeriod(
                        tenant_id=t1,
                        accounting_book_id=book_id,
                        year=2026,
                        month=12,
                        start_date=date(2026, 12, 1),
                        end_date=date(2026, 12, 31),
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                await session.execute(text("UPDATE finance.account SET parent_account_id = id WHERE code = '1000'"))

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(TaxRule(tenant_id=t1, tax_code_id=tax_id, rate=Decimal("0.200000"), calculation_order=1, effective_from=date(2026, 1, 1)))
                await session.flush()

        async with tenant_session(t1) as session:
            accounts = (await session.execute(text("SELECT count(*) FROM finance.account"))).scalar_one()
            assert accounts == 2
            deferred_fk = (
                await session.execute(
                    text("SELECT count(*) FROM pg_constraint WHERE conname = 'fk_reservation_tax_code'")
                )
            ).scalar_one()
            assert deferred_fk == 1

        async with tenant_session(t2) as session:
            books = (await session.execute(text("SELECT count(*) FROM finance.accounting_book"))).scalar_one()
            assert books == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (TaxComponent, TaxRule, TaxCode, DepositPolicy, CostCenter, Account, FinancialPeriod, AccountingBook):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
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


def test_finance_foundation() -> None:
    asyncio.run(_run())
