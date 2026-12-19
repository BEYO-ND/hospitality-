"""Finance AP/AR and payment services (DB-11)."""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.finance import (
    ApInvoice,
    ArInvoice,
    Asset,
    AssetCategory,
    AssetDepreciation,
    BankReconciliation,
    Budget,
    ConsolidationGroup,
    ConsolidationGroupMember,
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


class FinanceError(Exception):
    """Base class for finance document failures."""


async def create_ap_invoice(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    legal_entity_id: uuid.UUID,
    accounting_book_id: uuid.UUID,
    supplier_id: uuid.UUID,
    invoice_number: str,
    invoice_date: date,
    total_amount: Decimal,
    created_by: uuid.UUID,
    due_date: date | None = None,
    journal_entry_id: uuid.UUID | None = None,
) -> ApInvoice:
    if total_amount < 0:
        raise FinanceError("Amount cannot be negative")
    row = ApInvoice(
        tenant_id=tenant_id,
        property_id=property_id,
        legal_entity_id=legal_entity_id,
        accounting_book_id=accounting_book_id,
        supplier_id=supplier_id,
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        due_date=due_date,
        total_amount=total_amount,
        balance_amount=total_amount,
        journal_entry_id=journal_entry_id,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def create_ar_invoice(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    property_id: uuid.UUID,
    legal_entity_id: uuid.UUID,
    accounting_book_id: uuid.UUID,
    customer_type: str,
    invoice_number: str,
    invoice_date: date,
    total_amount: Decimal,
    created_by: uuid.UUID,
    due_date: date | None = None,
    folio_id: uuid.UUID | None = None,
    journal_entry_id: uuid.UUID | None = None,
) -> ArInvoice:
    if total_amount < 0:
        raise FinanceError("Amount cannot be negative")
    row = ArInvoice(
        tenant_id=tenant_id,
        property_id=property_id,
        legal_entity_id=legal_entity_id,
        accounting_book_id=accounting_book_id,
        folio_id=folio_id,
        customer_type=customer_type,
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        due_date=due_date,
        total_amount=total_amount,
        balance_amount=total_amount,
        journal_entry_id=journal_entry_id,
    )
    session.add(row)
    await session.flush()
    return row


async def record_payment(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    legal_entity_id: uuid.UUID,
    payment_type: str,
    amount: Decimal,
    paid_at: datetime,
    source_module: str,
    idempotency_key: str,
    created_by: uuid.UUID,
    allocations: list[tuple[str, uuid.UUID, Decimal]] | None = None,
    bank_account_id: uuid.UUID | None = None,
    supplier_id: uuid.UUID | None = None,
    folio_payment_id: uuid.UUID | None = None,
    accounting_book_id: uuid.UUID | None = None,
) -> Payment:
    """Record a payment and allocate it to AP or AR invoices.

    Each allocation is (kind, invoice_id, amount) with kind 'ap' or 'ar'.
    """
    existing = (
        await session.execute(
            select(Payment).where(
                Payment.tenant_id == tenant_id,
                Payment.source_module == source_module,
                Payment.idempotency_key == idempotency_key,
            )
        )
    ).scalars().first()
    if existing is not None:
        return existing
    if amount <= 0:
        raise FinanceError("Payment amount must be positive")
    direction = "outbound" if payment_type in ("ap", "refund") else "inbound"
    payment = Payment(
        tenant_id=tenant_id,
        payment_type=payment_type,
        direction=direction,
        legal_entity_id=legal_entity_id,
        bank_account_id=bank_account_id,
        supplier_id=supplier_id,
        folio_payment_id=folio_payment_id,
        accounting_book_id=accounting_book_id,
        amount=amount,
        paid_at=paid_at,
        status="approved",
        source_module=source_module,
        idempotency_key=idempotency_key,
        created_by=created_by,
    )
    session.add(payment)
    await session.flush()

    remaining = amount
    for kind, invoice_id, allocated in allocations or []:
        if allocated <= 0:
            raise FinanceError("Allocation amount must be positive")
        if allocated > remaining:
            raise FinanceError("Allocations exceed the payment amount")
        if kind == "ap":
            invoice = await session.get(ApInvoice, invoice_id)
        elif kind == "ar":
            invoice = await session.get(ArInvoice, invoice_id)
        else:
            raise FinanceError("Allocation kind must be ap or ar")
        if invoice is None:
            raise FinanceError("Invoice not found")
        if allocated > invoice.balance_amount:
            raise FinanceError("Allocation exceeds the invoice balance")
        session.add(
            PaymentAllocation(
                tenant_id=tenant_id,
                payment_id=payment.id,
                ap_invoice_id=invoice_id if kind == "ap" else None,
                ar_invoice_id=invoice_id if kind == "ar" else None,
                amount=allocated,
                allocated_at=datetime.now(timezone.utc),
                created_by=created_by,
            )
        )
        invoice.balance_amount -= allocated
        invoice.status = "paid" if invoice.balance_amount == 0 else "partially_paid"
        remaining -= allocated
    await session.flush()
    return payment


async def list_ap_invoices(session: AsyncSession) -> list[ApInvoice]:
    return list((await session.execute(select(ApInvoice).order_by(ApInvoice.invoice_date.desc()))).scalars().all())


async def list_ar_invoices(session: AsyncSession) -> list[ArInvoice]:
    return list((await session.execute(select(ArInvoice).order_by(ArInvoice.invoice_date.desc()))).scalars().all())


async def list_payments(session: AsyncSession) -> list[Payment]:
    return list((await session.execute(select(Payment).order_by(Payment.paid_at.desc()))).scalars().all())


async def create_journal_entry(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    accounting_book_id: uuid.UUID,
    financial_period_id: uuid.UUID,
    posting_date: date,
    source_module: str,
    idempotency_key: str,
    created_by: uuid.UUID,
    lines: list[dict],
    description: str | None = None,
) -> JournalEntry:
    if len(lines) < 2:
        raise FinanceError("A journal entry needs at least two lines")
    total_debit = Decimal("0")
    total_credit = Decimal("0")
    for index, line in enumerate(lines, start=1):
        debit = Decimal(line.get("debit_amount") or 0)
        credit = Decimal(line.get("credit_amount") or 0)
        if debit < 0 or credit < 0 or (debit > 0) == (credit > 0):
            raise FinanceError(f"Line {index} must have exactly one positive side")
        total_debit += debit
        total_credit += credit
    if total_debit != total_credit:
        raise FinanceError("Journal entry is not balanced")

    period = await session.get(FinancialPeriod, financial_period_id)
    if period is None or period.accounting_book_id != accounting_book_id:
        raise FinanceError("Financial period does not belong to the accounting book")
    if period.status != "open":
        raise FinanceError("Financial period is not open")
    if not (period.start_date <= posting_date <= period.end_date):
        raise FinanceError("Posting date is outside the financial period")

    entry = JournalEntry(
        tenant_id=tenant_id,
        accounting_book_id=accounting_book_id,
        financial_period_id=financial_period_id,
        journal_number=f"JE-{uuid.uuid4().hex[:10].upper()}",
        posting_date=posting_date,
        description=description,
        source_module=source_module,
        idempotency_key=idempotency_key,
        created_by=created_by,
    )
    session.add(entry)
    await session.flush()
    for index, line in enumerate(lines, start=1):
        session.add(
            JournalLine(
                tenant_id=tenant_id,
                accounting_book_id=accounting_book_id,
                journal_entry_id=entry.id,
                line_no=index,
                account_id=line["account_id"],
                cost_center_id=line.get("cost_center_id"),
                debit_amount=Decimal(line.get("debit_amount") or 0),
                credit_amount=Decimal(line.get("credit_amount") or 0),
                tax_code_id=line.get("tax_code_id"),
                tax_rate=Decimal(line["tax_rate"]) if line.get("tax_rate") is not None else None,
                description=line.get("description"),
            )
        )
    await session.flush()
    return entry


async def post_journal_entry(session: AsyncSession, *, journal_entry_id: uuid.UUID, posted_by: uuid.UUID) -> JournalEntry:
    entry = await session.get(JournalEntry, journal_entry_id)
    if entry is None:
        raise LookupError("Journal entry not found")
    if entry.status != "draft":
        raise FinanceError("Only a draft entry can be posted")
    period_status = await session.get(FinancialPeriod, entry.financial_period_id)
    if period_status is None or period_status.status != "open":
        raise FinanceError("Financial period is not open")
    entry.status = "posted"
    entry.posted_by = posted_by
    entry.posted_at = datetime.now(timezone.utc)
    await session.flush()
    return entry


async def create_reconciliation(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    bank_account_id: uuid.UUID,
    financial_period_id: uuid.UUID,
    statement_date: date,
    statement_balance: Decimal,
    book_balance: Decimal,
    created_by: uuid.UUID,
    notes: str | None = None,
) -> BankReconciliation:
    difference = statement_balance - book_balance
    row = BankReconciliation(
        tenant_id=tenant_id,
        bank_account_id=bank_account_id,
        financial_period_id=financial_period_id,
        statement_date=statement_date,
        statement_balance=statement_balance,
        book_balance=book_balance,
        difference_amount=difference,
        status="reconciled" if difference == 0 else "draft",
        notes=notes,
        created_by=created_by,
    )
    session.add(row)
    await session.flush()
    return row


async def reconcile_bank_account(session: AsyncSession, *, reconciliation_id: uuid.UUID) -> BankReconciliation:
    row = await session.get(BankReconciliation, reconciliation_id)
    if row is None:
        raise LookupError("Reconciliation not found")
    if row.difference_amount != 0:
        raise FinanceError("Difference must be zero before reconciliation")
    if row.status == "reconciled":
        raise FinanceError("Already reconciled")
    row.status = "reconciled"
    await session.flush()
    return row


async def create_financial_period(
    session: AsyncSession, *, tenant_id: uuid.UUID, accounting_book_id: uuid.UUID, year: int, month: int
) -> FinancialPeriod:
    import calendar
    from datetime import date as date_type

    if not 1 <= month <= 12:
        raise FinanceError("Month must be between 1 and 12")
    last_day = calendar.monthrange(year, month)[1]
    row = FinancialPeriod(
        tenant_id=tenant_id,
        accounting_book_id=accounting_book_id,
        year=year,
        month=month,
        start_date=date_type(year, month, 1),
        end_date=date_type(year, month, last_day),
    )
    session.add(row)
    await session.flush()
    return row


async def close_financial_period(session: AsyncSession, *, period_id: uuid.UUID, closed_by: uuid.UUID) -> FinancialPeriod:
    row = await session.get(FinancialPeriod, period_id)
    if row is None:
        raise LookupError("Financial period not found")
    if row.status != "open":
        raise FinanceError("Only an open period can be closed")
    row.status = "closed"
    row.closed_at = datetime.now(timezone.utc)
    row.closed_by = closed_by
    await session.flush()
    return row


async def lock_financial_period(session: AsyncSession, *, period_id: uuid.UUID) -> FinancialPeriod:
    row = await session.get(FinancialPeriod, period_id)
    if row is None:
        raise LookupError("Financial period not found")
    if row.status != "closed":
        raise FinanceError("Only a closed period can be locked")
    row.status = "locked"
    await session.flush()
    return row


async def reopen_financial_period(
    session: AsyncSession, *, period_id: uuid.UUID, actor_id: uuid.UUID
) -> FinancialPeriod:
    from app.services.audit import record_audit

    row = await session.get(FinancialPeriod, period_id)
    if row is None:
        raise LookupError("Financial period not found")
    if row.status == "open":
        raise FinanceError("Period is already open")
    row.status = "open"
    row.closed_at = None
    row.closed_by = None
    await session.flush()
    await record_audit(
        session,
        tenant_id=row.tenant_id,
        action_code="finance.period.reopened",
        actor_id=actor_id,
        resource_type="financial_period",
        resource_id=row.id,
    )
    return row


async def create_asset_category(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    code: str,
    name: str,
    useful_life_months: int,
    depreciation_method: str,
    created_by: uuid.UUID,
) -> AssetCategory:
    row = AssetCategory(
        tenant_id=tenant_id,
        code=code,
        name=name,
        useful_life_months=useful_life_months,
        depreciation_method=depreciation_method,
    )
    session.add(row)
    await session.flush()
    return row


async def create_asset(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    asset_number: str,
    category_id: uuid.UUID,
    legal_entity_id: uuid.UUID,
    accounting_book_id: uuid.UUID,
    acquisition_date: date,
    acquisition_cost: Decimal,
    created_by: uuid.UUID,
    property_id: uuid.UUID | None = None,
) -> Asset:
    row = Asset(
        tenant_id=tenant_id,
        asset_number=asset_number,
        category_id=category_id,
        property_id=property_id,
        legal_entity_id=legal_entity_id,
        accounting_book_id=accounting_book_id,
        acquisition_date=acquisition_date,
        acquisition_cost=acquisition_cost,
    )
    session.add(row)
    await session.flush()
    return row


async def run_depreciation(
    session: AsyncSession, *, accounting_book_id: uuid.UUID, financial_period_id: uuid.UUID
) -> list[AssetDepreciation]:
    period = await session.get(FinancialPeriod, financial_period_id)
    if period is None or period.accounting_book_id != accounting_book_id:
        raise FinanceError("Financial period does not belong to the accounting book")
    if period.status != "open":
        raise FinanceError("Financial period is not open")
    assets = list(
        (
            await session.execute(
                select(Asset).where(Asset.accounting_book_id == accounting_book_id, Asset.status == "in_service")
            )
        )
        .scalars()
        .all()
    )
    created: list[AssetDepreciation] = []
    for asset in assets:
        category = await session.get(AssetCategory, asset.category_id)
        if category is None or category.depreciation_method != "straight_line" or category.useful_life_months <= 0:
            continue
        existing = (
            await session.execute(
                select(AssetDepreciation.id).where(
                    AssetDepreciation.asset_id == asset.id,
                    AssetDepreciation.financial_period_id == financial_period_id,
                )
            )
        ).first()
        if existing is not None:
            continue
        remaining = asset.acquisition_cost - asset.accumulated_depreciation
        amount = min((asset.acquisition_cost / category.useful_life_months).quantize(Decimal("0.0001")), remaining)
        if amount <= 0:
            continue
        row = AssetDepreciation(
            tenant_id=asset.tenant_id,
            asset_id=asset.id,
            financial_period_id=financial_period_id,
            amount=amount,
            accumulated_amount=asset.accumulated_depreciation + amount,
            status="planned",
        )
        session.add(row)
        created.append(row)
    await session.flush()
    return created


async def post_depreciation(
    session: AsyncSession, *, depreciation_id: uuid.UUID, journal_entry_id: uuid.UUID
) -> AssetDepreciation:
    row = await session.get(AssetDepreciation, depreciation_id)
    if row is None:
        raise LookupError("Depreciation row not found")
    if row.status != "planned":
        raise FinanceError("Only a planned depreciation can be posted")
    journal = await session.get(JournalEntry, journal_entry_id)
    if journal is None or journal.status != "posted":
        raise FinanceError("Finance journal must exist and be posted")
    row.journal_entry_id = journal.id
    row.status = "posted"
    row.posted_at = datetime.now(timezone.utc)
    asset = await session.get(Asset, row.asset_id)
    asset.accumulated_depreciation += row.amount
    await session.flush()
    return row


async def create_budget(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    accounting_book_id: uuid.UUID,
    financial_period_id: uuid.UUID,
    amount: Decimal,
    cost_center_id: uuid.UUID | None = None,
    account_id: uuid.UUID | None = None,
) -> Budget:
    row = Budget(
        tenant_id=tenant_id,
        accounting_book_id=accounting_book_id,
        financial_period_id=financial_period_id,
        cost_center_id=cost_center_id,
        account_id=account_id,
        amount=amount,
    )
    session.add(row)
    await session.flush()
    return row


async def budget_variance(
    session: AsyncSession, *, accounting_book_id: uuid.UUID, financial_period_id: uuid.UUID
) -> list[dict]:
    """Budget versus posted actuals, matched on account and cost centre."""
    rows = (
        await session.execute(
            text(
                """
                SELECT b.id,
                       b.account_id,
                       b.cost_center_id,
                       b.amount AS budget_amount,
                       COALESCE((
                           SELECT SUM(jl.debit_amount - jl.credit_amount)
                           FROM finance.journal_line jl
                           JOIN finance.journal_entry je ON je.id = jl.journal_entry_id
                           WHERE je.tenant_id = b.tenant_id
                             AND je.status = 'posted'
                             AND je.financial_period_id = b.financial_period_id
                             AND jl.account_id IS NOT DISTINCT FROM b.account_id
                             AND jl.cost_center_id IS NOT DISTINCT FROM b.cost_center_id
                       ), 0) AS actual_amount
                FROM finance.budget b
                WHERE b.tenant_id = current_setting('app.tenant_id')::uuid
                  AND b.accounting_book_id = :book_id
                  AND b.financial_period_id = :period_id
                ORDER BY b.id
                """
            ),
            {"book_id": accounting_book_id, "period_id": financial_period_id},
        )
    ).all()
    return [
        {
            "budget_id": str(row.id),
            "account_id": str(row.account_id) if row.account_id else None,
            "cost_center_id": str(row.cost_center_id) if row.cost_center_id else None,
            "budget_amount": str(Decimal(row.budget_amount).quantize(Decimal("0.0001"))),
            "actual_amount": str(Decimal(row.actual_amount).quantize(Decimal("0.0001"))),
            "variance": str((Decimal(row.budget_amount) - Decimal(row.actual_amount)).quantize(Decimal("0.0001"))),
        }
        for row in rows
    ]


async def create_consolidation_group(
    session: AsyncSession, *, tenant_id: uuid.UUID, organization_id: uuid.UUID, code: str, name: str
) -> ConsolidationGroup:
    row = ConsolidationGroup(tenant_id=tenant_id, organization_id=organization_id, code=code, name=name)
    session.add(row)
    await session.flush()
    return row


async def add_group_member(
    session: AsyncSession, *, group_id: uuid.UUID, legal_entity_id: uuid.UUID, effective_from: date
) -> ConsolidationGroupMember:
    group = await session.get(ConsolidationGroup, group_id)
    if group is None:
        raise LookupError("Consolidation group not found")
    row = ConsolidationGroupMember(
        tenant_id=group.tenant_id,
        consolidation_group_id=group.id,
        legal_entity_id=legal_entity_id,
        effective_from=effective_from,
    )
    session.add(row)
    await session.flush()
    return row


async def create_intercompany_transaction(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    from_legal_entity_id: uuid.UUID,
    to_legal_entity_id: uuid.UUID,
    transaction_date: date,
    amount: Decimal,
    property_id: uuid.UUID | None = None,
    description: str | None = None,
) -> IntercompanyTransaction:
    if from_legal_entity_id == to_legal_entity_id:
        raise FinanceError("Intercompany entities must differ")
    if amount <= 0:
        raise FinanceError("Amount must be positive")
    row = IntercompanyTransaction(
        tenant_id=tenant_id,
        from_legal_entity_id=from_legal_entity_id,
        to_legal_entity_id=to_legal_entity_id,
        property_id=property_id,
        transaction_date=transaction_date,
        amount=amount,
        description=description,
    )
    session.add(row)
    await session.flush()
    return row


async def eliminate_intercompany(
    session: AsyncSession,
    *,
    intercompany_transaction_id: uuid.UUID,
    consolidation_group_id: uuid.UUID,
    financial_period_id: uuid.UUID,
    created_by: uuid.UUID,
) -> EliminationEntry:
    transaction = await session.get(IntercompanyTransaction, intercompany_transaction_id)
    if transaction is None:
        raise LookupError("Intercompany transaction not found")
    entry = EliminationEntry(
        tenant_id=transaction.tenant_id,
        consolidation_group_id=consolidation_group_id,
        financial_period_id=financial_period_id,
        intercompany_transaction_id=transaction.id,
        amount=transaction.amount,
        created_by=created_by,
    )
    session.add(entry)
    transaction.status = "eliminated"
    await session.flush()
    return entry


async def create_tax_code(
    session: AsyncSession, *, tenant_id: uuid.UUID, code: str, name: str, description: str | None = None
) -> TaxCode:
    row = TaxCode(tenant_id=tenant_id, code=code, name=name, description=description)
    session.add(row)
    await session.flush()
    return row


async def create_tax_rule(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    tax_code_id: uuid.UUID,
    rate: Decimal,
    calculation_order: int,
    effective_from: date,
    effective_to: date | None = None,
) -> TaxRule:
    if rate < 0:
        raise FinanceError("Tax rate cannot be negative")
    if calculation_order < 1:
        raise FinanceError("Calculation order must be positive")
    row = TaxRule(
        tenant_id=tenant_id,
        tax_code_id=tax_code_id,
        rate=rate,
        calculation_order=calculation_order,
        effective_from=effective_from,
        effective_to=effective_to,
    )
    session.add(row)
    await session.flush()
    return row


async def create_tax_component(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    tax_rule_id: uuid.UUID,
    component_tax_code_id: uuid.UUID,
    calculation_order: int,
    base_includes_prior_components: bool = False,
) -> TaxComponent:
    if calculation_order < 1:
        raise FinanceError("Calculation order must be positive")
    row = TaxComponent(
        tenant_id=tenant_id,
        tax_rule_id=tax_rule_id,
        component_tax_code_id=component_tax_code_id,
        calculation_order=calculation_order,
        base_includes_prior_components=base_includes_prior_components,
    )
    session.add(row)
    await session.flush()
    return row
