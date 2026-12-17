"""Integration test: budgets, assets, consolidation and eliminations.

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
    Asset,
    AssetCategory,
    AssetDepreciation,
    Budget,
    ConsolidationGroup,
    EliminationEntry,
    FinancialPeriod,
    IntercompanyTransaction,
)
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
        session.add(Tenant(id=t1, code=f"tail-one-{suffix}", name="Tail One", region_code="eu-west", currency_code="EUR"))
        session.add(Tenant(id=t2, code=f"tail-two-{suffix}", name="Tail Two", region_code="us-east", currency_code="USD"))
        session.add(User(id=u1, email=f"tail-{suffix}@example.com", display_name="Tail User"))
        await session.commit()

    try:
        async with tenant_session(t1) as session:
            org = Organization(tenant_id=t1, code="org", name="Org", organization_type="group", created_by=u1)
            session.add(org)
            await session.flush()
            entity = LegalEntity(tenant_id=t1, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=u1)
            entity2 = LegalEntity(tenant_id=t1, organization_id=org.id, code="LE2", legal_name="Legal Two", created_by=u1)
            session.add_all([entity, entity2])
            await session.flush()
            book = AccountingBook(tenant_id=t1, legal_entity_id=entity.id, code="MAIN", name="Main", book_type="operational", created_by=u1)
            session.add(book)
            await session.flush()
            period = FinancialPeriod(tenant_id=t1, accounting_book_id=book.id, year=2026, month=12, start_date=date(2026, 12, 1), end_date=date(2026, 12, 31))
            account = Account(tenant_id=t1, code="1000", name="Assets", account_type="asset", created_by=u1)
            session.add_all([period, account])
            await session.flush()
            session.add(Budget(tenant_id=t1, accounting_book_id=book.id, financial_period_id=period.id, amount=Decimal("1000.0000")))
            category = AssetCategory(tenant_id=t1, code="EQ", name="Equipment", useful_life_months=60, depreciation_method="straight_line")
            session.add(category)
            await session.flush()
            asset = Asset(
                tenant_id=t1,
                asset_number="AST-1",
                category_id=category.id,
                legal_entity_id=entity.id,
                accounting_book_id=book.id,
                acquisition_date=date(2026, 1, 1),
                acquisition_cost=Decimal("6000.0000"),
            )
            session.add(asset)
            await session.flush()
            session.add(
                AssetDepreciation(
                    tenant_id=t1,
                    asset_id=asset.id,
                    financial_period_id=period.id,
                    amount=Decimal("100.0000"),
                    accumulated_amount=Decimal("100.0000"),
                )
            )
            group = ConsolidationGroup(tenant_id=t1, organization_id=org.id, code="GRP", name="Group")
            session.add(group)
            await session.flush()
            intercompany = IntercompanyTransaction(
                tenant_id=t1,
                from_legal_entity_id=entity.id,
                to_legal_entity_id=entity2.id,
                transaction_date=date(2026, 12, 17),
                amount=Decimal("500.0000"),
            )
            session.add(intercompany)
            await session.flush()
            session.add(
                EliminationEntry(
                    tenant_id=t1,
                    consolidation_group_id=group.id,
                    financial_period_id=period.id,
                    amount=Decimal("500.0000"),
                    created_by=u1,
                )
            )
            book_id, period_id, asset_id, group_id, _intercompany_id = book.id, period.id, asset.id, group.id, intercompany.id
            entity_id = entity.id

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(Budget(tenant_id=t1, accounting_book_id=book_id, financial_period_id=period_id, amount=Decimal("1.0000")))
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    AssetDepreciation(
                        tenant_id=t1,
                        asset_id=asset_id,
                        financial_period_id=period_id,
                        amount=Decimal("100.0000"),
                        accumulated_amount=Decimal("200.0000"),
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    EliminationEntry(
                        tenant_id=t1,
                        consolidation_group_id=group_id,
                        financial_period_id=period_id,
                        amount=Decimal("1.0000"),
                        created_by=u1,
                    )
                )
                await session.flush()

        with pytest.raises(IntegrityError):
            async with tenant_session(t1) as session:
                session.add(
                    IntercompanyTransaction(
                        tenant_id=t1,
                        from_legal_entity_id=entity_id,
                        to_legal_entity_id=entity_id,
                        transaction_date=date(2026, 12, 17),
                        amount=Decimal("1.0000"),
                    )
                )
                await session.flush()

        async with tenant_session(t1) as session:
            budgets = (await session.execute(text("SELECT count(*) FROM finance.budget"))).scalar_one()
            assert budgets == 1
            eliminations = (await session.execute(text("SELECT count(*) FROM finance.elimination_entry"))).scalar_one()
            assert eliminations == 1

        async with tenant_session(t2) as session:
            budgets = (await session.execute(text("SELECT count(*) FROM finance.budget"))).scalar_one()
            assert budgets == 0
    finally:
        for tenant_id in (t1, t2):
            async with tenant_session(tenant_id) as session:
                for model in (EliminationEntry, IntercompanyTransaction, AssetDepreciation, ConsolidationGroup, Asset, AssetCategory, Budget, Account, FinancialPeriod, AccountingBook):
                    await session.execute(delete(model).where(model.tenant_id == tenant_id))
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


def test_finance_tail() -> None:
    asyncio.run(_run())
