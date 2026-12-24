"""API tests for AP/AR invoices and payments.

Needs the local PostgreSQL database with migrations applied.
"""
import asyncio
import uuid
from datetime import date, datetime, timezone

import httpx
import pytest
from sqlalchemy import delete, text

from app.db import get_engine, get_session_factory
from app.main import app
from app.models.finance import (
    Account,
    AccountingBook,
    ApInvoice,
    ArInvoice,
    Asset,
    AssetCategory,
    AssetDepreciation,
    BankAccount,
    BankReconciliation,
    Budget,
    ConsolidationGroup,
    ConsolidationGroupMember,
    CostCenter,
    EliminationEntry,
    FinancialPeriod,
    IntercompanyTransaction,
    JournalEntry,
    JournalLine,
    Payment,
    PaymentAllocation,
    TaxCode,
    TaxComponent,
    TaxRule,
)
from app.models.identity import Permission, Role, RolePermission, TenantMembership, TenantMembershipRole, User
from app.models.organization import LegalEntity, Organization, Property
from app.models.procurement import Supplier
from app.models.tenancy import Tenant
from app.services.modules import module_code_for
from app.tenant_context import tenant_session

PERMISSION_CODES = [
    "finance.ap_invoice.read",
    "finance.ap_invoice.create",
    "finance.ar_invoice.read",
    "finance.ar_invoice.create",
    "finance.payment.read",
    "finance.payment.record",
    "finance.journal.read",
    "finance.journal.create",
    "finance.journal.post",
    "finance.bank_account.read",
    "finance.bank_account.create",
    "finance.reconciliation.read",
    "finance.reconciliation.create",
    "finance.period.read",
    "finance.period.manage",
    "finance.period.close",
    "finance.period.reopen",
    "finance.asset.read",
    "finance.asset.create",
    "finance.depreciation.run",
    "finance.depreciation.post",
    "finance.budget.read",
    "finance.budget.create",
    "finance.consolidation.read",
    "finance.consolidation.manage",
    "finance.tax.read",
    "finance.tax.create",
    "finance.account.read",
    "finance.account.create",
    "finance.cost_center.read",
    "finance.cost_center.create",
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
        session.add(Tenant(id=tenant_id, code=f"finapi-{suffix}", name="Finance API", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=user_id, email=f"finapi-{suffix}@example.com", display_name="Finance API User"))
        permission_ids = []
        for code in PERMISSION_CODES:
            existing = (await session.execute(text("SELECT id FROM identity.permission WHERE code = :code"), {"code": code})).scalar_one_or_none()
            if existing is None:
                row = Permission(code=code, module_code=module_code_for("finance"))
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
            entity = LegalEntity(tenant_id=tenant_id, organization_id=org.id, code="LE1", legal_name="Legal One", created_by=user_id)
            supplier = Supplier(tenant_id=tenant_id, code="SUP", name="Supplier", supplier_type="goods", created_by=user_id)
            session.add_all([prop, entity, supplier])
            await session.flush()
            book = AccountingBook(tenant_id=tenant_id, legal_entity_id=entity.id, code="MAIN", name="Main", book_type="operational", created_by=user_id)
            session.add(book)
            await session.flush()
            period = FinancialPeriod(tenant_id=tenant_id, accounting_book_id=book.id, year=2026, month=12, start_date=date(2026, 12, 1), end_date=date(2026, 12, 31))
            cash = Account(tenant_id=tenant_id, code="1100", name="Cash", account_type="asset", created_by=user_id)
            revenue = Account(tenant_id=tenant_id, code="4000", name="Revenue", account_type="revenue", created_by=user_id)
            session.add_all([period, cash, revenue])
            await session.flush()
            period_id, cash_id, revenue_id = period.id, cash.id, revenue.id
            role = Role(tenant_id=tenant_id, code="finance", name="Finance", created_by=user_id)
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
            property_id, entity_id, supplier_id, book_id = prop.id, entity.id, supplier.id, book.id
            membership_id = membership.id

        headers = {"X-Tenant-Id": str(tenant_id), "X-Membership-Id": str(membership_id)}
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            ap = await client.post(
                "/api/v1/ap-invoices",
                json={
                    "property_id": str(property_id),
                    "legal_entity_id": str(entity_id),
                    "accounting_book_id": str(book_id),
                    "supplier_id": str(supplier_id),
                    "invoice_number": "AP-1",
                    "invoice_date": "2026-12-17",
                    "total_amount": "100.0000",
                },
                headers=headers,
            )
            assert ap.status_code == 201
            ap_id = ap.json()["id"]

            partial = await client.post(
                "/api/v1/payments",
                json={
                    "legal_entity_id": str(entity_id),
                    "payment_type": "ap",
                    "amount": "60.0000",
                    "paid_at": datetime.now(timezone.utc).isoformat(),
                    "source_module": "test",
                    "idempotency_key": "pay-1",
                    "allocations": [{"kind": "ap", "invoice_id": ap_id, "amount": "60.0000"}],
                },
                headers=headers,
            )
            assert partial.status_code == 201
            payment_id = partial.json()["id"]

            replay = await client.post(
                "/api/v1/payments",
                json={
                    "legal_entity_id": str(entity_id),
                    "payment_type": "ap",
                    "amount": "60.0000",
                    "paid_at": datetime.now(timezone.utc).isoformat(),
                    "source_module": "test",
                    "idempotency_key": "pay-1",
                    "allocations": [{"kind": "ap", "invoice_id": ap_id, "amount": "60.0000"}],
                },
                headers=headers,
            )
            assert replay.status_code == 201
            assert replay.json()["id"] == payment_id

            invoices = await client.get("/api/v1/ap-invoices", headers=headers)
            assert invoices.json()[0]["balance"] == "40.0000"
            assert invoices.json()[0]["status"] == "partially_paid"

            settle = await client.post(
                "/api/v1/payments",
                json={
                    "legal_entity_id": str(entity_id),
                    "payment_type": "ap",
                    "amount": "40.0000",
                    "paid_at": datetime.now(timezone.utc).isoformat(),
                    "source_module": "test",
                    "idempotency_key": "pay-2",
                    "allocations": [{"kind": "ap", "invoice_id": ap_id, "amount": "40.0000"}],
                },
                headers=headers,
            )
            assert settle.status_code == 201
            invoices = await client.get("/api/v1/ap-invoices", headers=headers)
            assert invoices.json()[0]["status"] == "paid"
            assert invoices.json()[0]["balance"] == "0.0000"

            over = await client.post(
                "/api/v1/payments",
                json={
                    "legal_entity_id": str(entity_id),
                    "payment_type": "ap",
                    "amount": "999.0000",
                    "paid_at": datetime.now(timezone.utc).isoformat(),
                    "source_module": "test",
                    "idempotency_key": "pay-3",
                    "allocations": [{"kind": "ap", "invoice_id": ap_id, "amount": "999.0000"}],
                },
                headers=headers,
            )
            assert over.status_code == 409

            ar = await client.post(
                "/api/v1/ar-invoices",
                json={
                    "property_id": str(property_id),
                    "legal_entity_id": str(entity_id),
                    "accounting_book_id": str(book_id),
                    "customer_type": "company",
                    "invoice_number": "AR-1",
                    "invoice_date": "2026-12-17",
                    "total_amount": "50.0000",
                },
                headers=headers,
            )
            assert ar.status_code == 201
            ar_id = ar.json()["id"]
            ar_payment = await client.post(
                "/api/v1/payments",
                json={
                    "legal_entity_id": str(entity_id),
                    "payment_type": "ar",
                    "amount": "50.0000",
                    "paid_at": datetime.now(timezone.utc).isoformat(),
                    "source_module": "test",
                    "idempotency_key": "pay-ar-1",
                    "allocations": [{"kind": "ar", "invoice_id": ar_id, "amount": "50.0000"}],
                },
                headers=headers,
            )
            assert ar_payment.status_code == 201
            ar_list = await client.get("/api/v1/ar-invoices", headers=headers)
            assert ar_list.json()[0]["status"] == "paid"

            payments = await client.get("/api/v1/payments", headers=headers)
            assert len(payments.json()) == 3

            bank = await client.post(
                "/api/v1/bank-accounts",
                json={"legal_entity_id": str(entity_id), "bank_name": "Main Bank", "account_number_masked": "****1234"},
                headers=headers,
            )
            assert bank.status_code == 201
            duplicate_bank = await client.post(
                "/api/v1/bank-accounts",
                json={"legal_entity_id": str(entity_id), "bank_name": "Main Bank", "account_number_masked": "****1234"},
                headers=headers,
            )
            assert duplicate_bank.status_code == 409
            banks = await client.get("/api/v1/bank-accounts", headers=headers)
            assert len(banks.json()) == 1
            bank_id = bank.json()["id"]

            balanced = await client.post(
                "/api/v1/bank-reconciliations",
                json={
                    "bank_account_id": bank_id,
                    "financial_period_id": str(period_id),
                    "statement_date": "2026-12-31",
                    "statement_balance": "1000.0000",
                    "book_balance": "1000.0000",
                },
                headers=headers,
            )
            assert balanced.status_code == 201
            assert balanced.json()["difference"] == "0.0000"
            assert balanced.json()["status"] == "reconciled"
            already = await client.post(f"/api/v1/bank-reconciliations/{balanced.json()['id']}/reconcile", headers=headers)
            assert already.status_code == 409

            disputed = await client.post(
                "/api/v1/bank-reconciliations",
                json={
                    "bank_account_id": bank_id,
                    "financial_period_id": str(period_id),
                    "statement_date": "2026-12-30",
                    "statement_balance": "100.0000",
                    "book_balance": "90.0000",
                },
                headers=headers,
            )
            assert disputed.status_code == 201
            assert disputed.json()["difference"] == "10.0000"
            cannot = await client.post(f"/api/v1/bank-reconciliations/{disputed.json()['id']}/reconcile", headers=headers)
            assert cannot.status_code == 409
            reconciliations = await client.get("/api/v1/bank-reconciliations", headers=headers)
            assert len(reconciliations.json()) == 2

            entry = await client.post(
                "/api/v1/journal-entries",
                json={
                    "accounting_book_id": str(book_id),
                    "financial_period_id": str(period_id),
                    "posting_date": "2026-12-17",
                    "source_module": "test",
                    "idempotency_key": "je-1",
                    "lines": [
                        {"account_id": str(cash_id), "debit_amount": "100.0000"},
                        {"account_id": str(revenue_id), "credit_amount": "100.0000"},
                    ],
                },
                headers=headers,
            )
            assert entry.status_code == 201
            journal_id = entry.json()["id"]

            unbalanced = await client.post(
                "/api/v1/journal-entries",
                json={
                    "accounting_book_id": str(book_id),
                    "financial_period_id": str(period_id),
                    "posting_date": "2026-12-17",
                    "source_module": "test",
                    "idempotency_key": "je-2",
                    "lines": [
                        {"account_id": str(cash_id), "debit_amount": "100.0000"},
                        {"account_id": str(revenue_id), "credit_amount": "90.0000"},
                    ],
                },
                headers=headers,
            )
            assert unbalanced.status_code == 409

            posted = await client.post(f"/api/v1/journal-entries/{journal_id}/post", headers=headers)
            assert posted.status_code == 200
            assert posted.json()["status"] == "posted"
            repost = await client.post(f"/api/v1/journal-entries/{journal_id}/post", headers=headers)
            assert repost.status_code == 409
            entries = await client.get("/api/v1/journal-entries", headers=headers)
            assert len(entries.json()) == 1

            new_period = await client.post(
                "/api/v1/financial-periods",
                json={"accounting_book_id": str(book_id), "year": 2027, "month": 1},
                headers=headers,
            )
            assert new_period.status_code == 201
            new_period_id = new_period.json()["id"]
            duplicate_period = await client.post(
                "/api/v1/financial-periods",
                json={"accounting_book_id": str(book_id), "year": 2027, "month": 1},
                headers=headers,
            )
            assert duplicate_period.status_code == 409
            lock_open = await client.post(f"/api/v1/financial-periods/{new_period_id}/lock", headers=headers)
            assert lock_open.status_code == 409
            closed = await client.post(f"/api/v1/financial-periods/{new_period_id}/close", headers=headers)
            assert closed.status_code == 200
            assert closed.json()["status"] == "closed"
            journal_in_closed = await client.post(
                "/api/v1/journal-entries",
                json={
                    "accounting_book_id": str(book_id),
                    "financial_period_id": new_period_id,
                    "posting_date": "2027-01-15",
                    "source_module": "test",
                    "idempotency_key": "je-closed",
                    "lines": [
                        {"account_id": str(cash_id), "debit_amount": "1.0000"},
                        {"account_id": str(revenue_id), "credit_amount": "1.0000"},
                    ],
                },
                headers=headers,
            )
            assert journal_in_closed.status_code == 409
            locked = await client.post(f"/api/v1/financial-periods/{new_period_id}/lock", headers=headers)
            assert locked.status_code == 200
            assert locked.json()["status"] == "locked"
            reopened = await client.post(f"/api/v1/financial-periods/{new_period_id}/reopen", headers=headers)
            assert reopened.status_code == 200
            assert reopened.json()["status"] == "open"
            periods = await client.get("/api/v1/financial-periods", headers=headers)
            assert len(periods.json()) == 2
            assert all(p["start_date"] <= p["end_date"] and p["accounting_book_id"] for p in periods.json())
            books = await client.get("/api/v1/accounting-books", headers=headers)
            assert books.status_code == 200
            assert [b["code"] for b in books.json()] == ["MAIN"]
            assert {"id", "code", "name", "status"} <= set(books.json()[0])

            category = await client.post(
                "/api/v1/asset-categories",
                json={"code": "HVAC", "name": "HVAC", "useful_life_months": 12},
                headers=headers,
            )
            assert category.status_code == 201
            asset = await client.post(
                "/api/v1/assets",
                json={
                    "asset_number": "AST-1",
                    "category_id": category.json()["id"],
                    "legal_entity_id": str(entity_id),
                    "accounting_book_id": str(book_id),
                    "acquisition_date": "2026-01-01",
                    "acquisition_cost": "1200.0000",
                },
                headers=headers,
            )
            assert asset.status_code == 201
            run = await client.post(
                "/api/v1/assets/depreciation-run",
                json={"accounting_book_id": str(book_id), "financial_period_id": str(period_id)},
                headers=headers,
            )
            assert run.status_code == 201
            assert run.json()[0]["amount"] == "100.0000"
            posted_depreciation = await client.post(
                f"/api/v1/asset-depreciations/{run.json()[0]['id']}/post",
                json={"journal_entry_id": str(journal_id)},
                headers=headers,
            )
            assert posted_depreciation.status_code == 200
            assert posted_depreciation.json()["status"] == "posted"
            assets = await client.get("/api/v1/assets", headers=headers)
            assert assets.json()[0]["accumulated_depreciation"] == "100.0000"
            second_run = await client.post(
                "/api/v1/assets/depreciation-run",
                json={"accounting_book_id": str(book_id), "financial_period_id": str(period_id)},
                headers=headers,
            )
            assert second_run.status_code == 201
            assert second_run.json() == []

            budget = await client.post(
                "/api/v1/budgets",
                json={
                    "accounting_book_id": str(book_id),
                    "financial_period_id": str(period_id),
                    "account_id": str(cash_id),
                    "amount": "80.0000",
                },
                headers=headers,
            )
            assert budget.status_code == 201
            duplicate_budget = await client.post(
                "/api/v1/budgets",
                json={
                    "accounting_book_id": str(book_id),
                    "financial_period_id": str(period_id),
                    "account_id": str(cash_id),
                    "amount": "90.0000",
                },
                headers=headers,
            )
            assert duplicate_budget.status_code == 409
            variance = await client.get(
                f"/api/v1/budgets/variance?accounting_book_id={book_id}&financial_period_id={period_id}",
                headers=headers,
            )
            assert variance.status_code == 200
            assert variance.json()[0]["budget_amount"] == "80.0000"
            assert variance.json()[0]["actual_amount"] == "100.0000"
            assert variance.json()[0]["variance"] == "-20.0000"

            async with tenant_session(tenant_id) as session:
                entity2 = LegalEntity(
                    tenant_id=tenant_id, organization_id=org.id, code="LE2", legal_name="Legal Two", created_by=user_id
                )
                session.add(entity2)
                await session.flush()
                entity2_id = entity2.id

            group = await client.post(
                "/api/v1/consolidation-groups",
                json={"organization_id": str(org.id), "code": "GRP", "name": "Group"},
                headers=headers,
            )
            assert group.status_code == 201
            group_id = group.json()["id"]
            member = await client.post(
                f"/api/v1/consolidation-groups/{group_id}/members",
                json={"legal_entity_id": str(entity_id), "effective_from": "2026-01-01"},
                headers=headers,
            )
            assert member.status_code == 201
            duplicate_member = await client.post(
                f"/api/v1/consolidation-groups/{group_id}/members",
                json={"legal_entity_id": str(entity_id), "effective_from": "2026-01-01"},
                headers=headers,
            )
            assert duplicate_member.status_code == 409
            intercompany = await client.post(
                "/api/v1/intercompany-transactions",
                json={
                    "from_legal_entity_id": str(entity_id),
                    "to_legal_entity_id": str(entity2_id),
                    "transaction_date": "2026-12-18",
                    "amount": "500.0000",
                },
                headers=headers,
            )
            assert intercompany.status_code == 201
            same_entity = await client.post(
                "/api/v1/intercompany-transactions",
                json={
                    "from_legal_entity_id": str(entity_id),
                    "to_legal_entity_id": str(entity_id),
                    "transaction_date": "2026-12-18",
                    "amount": "1.0000",
                },
                headers=headers,
            )
            assert same_entity.status_code == 409
            elimination = await client.post(
                f"/api/v1/intercompany-transactions/{intercompany.json()['id']}/eliminate",
                json={"consolidation_group_id": group_id, "financial_period_id": str(period_id)},
                headers=headers,
            )
            assert elimination.status_code == 201
            duplicate_elimination = await client.post(
                f"/api/v1/intercompany-transactions/{intercompany.json()['id']}/eliminate",
                json={"consolidation_group_id": group_id, "financial_period_id": str(period_id)},
                headers=headers,
            )
            assert duplicate_elimination.status_code == 409
            eliminations = await client.get("/api/v1/elimination-entries", headers=headers)
            assert len(eliminations.json()) == 1

            new_account = await client.post(
                "/api/v1/accounts",
                json={"code": "1200", "name": "Bank", "account_type": "asset", "parent_account_id": str(cash_id)},
                headers=headers,
            )
            assert new_account.status_code == 201
            duplicate_account = await client.post(
                "/api/v1/accounts", json={"code": "1200", "name": "Bank", "account_type": "asset"}, headers=headers
            )
            assert duplicate_account.status_code == 409
            accounts = await client.get("/api/v1/accounts", headers=headers)
            assert len(accounts.json()) == 3

            cost_center = await client.post(
                "/api/v1/cost-centers", json={"code": "FO", "name": "Front Office"}, headers=headers
            )
            assert cost_center.status_code == 201
            duplicate_cost_center = await client.post(
                "/api/v1/cost-centers", json={"code": "FO", "name": "Front Office"}, headers=headers
            )
            assert duplicate_cost_center.status_code == 409
            cost_centers = await client.get("/api/v1/cost-centers", headers=headers)
            assert len(cost_centers.json()) == 1

            tax_code = await client.post("/api/v1/tax-codes", json={"code": "VAT10", "name": "VAT 10"}, headers=headers)
            assert tax_code.status_code == 201
            duplicate_tax_code = await client.post("/api/v1/tax-codes", json={"code": "VAT10", "name": "VAT 10"}, headers=headers)
            assert duplicate_tax_code.status_code == 409
            tax_rule = await client.post(
                f"/api/v1/tax-codes/{tax_code.json()['id']}/rules",
                json={"rate": "0.100000", "effective_from": "2026-01-01"},
                headers=headers,
            )
            assert tax_rule.status_code == 201
            duplicate_tax_rule = await client.post(
                f"/api/v1/tax-codes/{tax_code.json()['id']}/rules",
                json={"rate": "0.200000", "effective_from": "2026-01-01"},
                headers=headers,
            )
            assert duplicate_tax_rule.status_code == 409
            component = await client.post(
                f"/api/v1/tax-rules/{tax_rule.json()['id']}/components",
                json={"component_tax_code_id": tax_code.json()["id"]},
                headers=headers,
            )
            assert component.status_code == 201
            rules = await client.get(f"/api/v1/tax-codes/{tax_code.json()['id']}/rules", headers=headers)
            assert len(rules.json()) == 1
            codes = await client.get("/api/v1/tax-codes", headers=headers)
            assert len(codes.json()) == 1
    finally:
        async with tenant_session(tenant_id) as session:
            for model in (TaxComponent, TaxRule, TaxCode, CostCenter):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            for model in (EliminationEntry, IntercompanyTransaction, ConsolidationGroupMember, ConsolidationGroup):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(text("ALTER TABLE finance.journal_entry DISABLE TRIGGER trg_journal_entry_immutable"))
            await session.execute(text("ALTER TABLE finance.journal_line DISABLE TRIGGER trg_journal_line_immutable"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log NO FORCE ROW LEVEL SECURITY"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log DISABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(text("DELETE FROM audit.platform_audit_log WHERE tenant_id = :t"), {"t": tenant_id})
            await session.execute(text("ALTER TABLE audit.platform_audit_log ENABLE TRIGGER trg_platform_audit_log_immutable"))
            await session.execute(text("ALTER TABLE audit.platform_audit_log FORCE ROW LEVEL SECURITY"))
            for model in (AssetDepreciation, Asset, AssetCategory, Budget):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            for model in (BankReconciliation, JournalLine, JournalEntry, Account, FinancialPeriod):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(text("ALTER TABLE finance.journal_entry ENABLE TRIGGER trg_journal_entry_immutable"))
            await session.execute(text("ALTER TABLE finance.journal_line ENABLE TRIGGER trg_journal_line_immutable"))
            for model in (PaymentAllocation, Payment, ApInvoice, ArInvoice, BankAccount, AccountingBook):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Supplier).where(Supplier.tenant_id == tenant_id))
            for model in (Property, LegalEntity, TenantMembershipRole, RolePermission, TenantMembership, Role):
                await session.execute(delete(model).where(model.tenant_id == tenant_id))
            await session.execute(delete(Organization).where(Organization.tenant_id == tenant_id))
        async with get_session_factory()() as session:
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


def test_finance_ap_ar_api() -> None:
    asyncio.run(_run())
