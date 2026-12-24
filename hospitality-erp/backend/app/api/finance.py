"""Finance AP/AR and payment endpoints."""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import TenantPrincipal, get_tenant_session, require_permission
from app.idempotency import IdempotentRoute
from app.models.finance import (
    Account,
    AccountingBook,
    Asset,
    AssetCategory,
    BankAccount,
    BankReconciliation,
    Budget,
    ConsolidationGroup,
    CostCenter,
    EliminationEntry,
    FinancialPeriod,
    IntercompanyTransaction,
    TaxCode,
    TaxRule,
)
from app.schemas.finance import (
    AccountCreate,
    AccountingBookCreate,
    ApInvoiceCreate,
    ArInvoiceCreate,
    AssetCategoryCreate,
    AssetCreate,
    BankAccountCreate,
    BankReconciliationCreate,
    BudgetCreate,
    ConsolidationGroupCreate,
    ConsolidationMemberCreate,
    CostCenterCreate,
    DepreciationPost,
    DepreciationRun,
    EliminateRequest,
    FinancialPeriodCreate,
    IntercompanyCreate,
    JournalEntryCreate,
    PaymentCreate,
    TaxCodeCreate,
    TaxComponentCreate,
    TaxRuleCreate,
)
from app.services import finance as service

router = APIRouter(prefix="/api/v1", tags=["finance"], route_class=IdempotentRoute)


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, IntegrityError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate number or invalid reference")
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc) or "Conflict")


@router.get("/ap-invoices")
async def list_ap_invoices(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.ap_invoice.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await service.list_ap_invoices(session)
    return [
        {"id": str(r.id), "invoice_number": r.invoice_number, "total": str(r.total_amount), "balance": str(r.balance_amount), "status": r.status}
        for r in rows
    ]


@router.post("/ap-invoices", status_code=status.HTTP_201_CREATED)
async def create_ap_invoice(
    payload: ApInvoiceCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.ap_invoice.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_ap_invoice(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except (service.FinanceError, IntegrityError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "balance": str(row.balance_amount), "status": row.status}


@router.get("/ar-invoices")
async def list_ar_invoices(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.ar_invoice.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await service.list_ar_invoices(session)
    return [
        {"id": str(r.id), "invoice_number": r.invoice_number, "total": str(r.total_amount), "balance": str(r.balance_amount), "status": r.status}
        for r in rows
    ]


@router.post("/ar-invoices", status_code=status.HTTP_201_CREATED)
async def create_ar_invoice(
    payload: ArInvoiceCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.ar_invoice.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_ar_invoice(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except (service.FinanceError, IntegrityError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "balance": str(row.balance_amount), "status": row.status}


@router.get("/payments")
async def list_payments(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.payment.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = await service.list_payments(session)
    return [
        {"id": str(r.id), "payment_type": r.payment_type, "direction": r.direction, "amount": str(r.amount), "status": r.status}
        for r in rows
    ]


@router.post("/payments", status_code=status.HTTP_201_CREATED)
async def record_payment(
    payload: PaymentCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.payment.record"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        payment = await service.record_payment(
            session,
            tenant_id=principal.tenant_id,
            created_by=principal.user_id,
            allocations=[(a.kind, a.invoice_id, a.amount) for a in payload.allocations],
            **payload.model_dump(exclude={"allocations"}),
        )
    except (service.FinanceError, IntegrityError) as exc:
        raise _error(exc)
    return {"id": str(payment.id), "amount": str(payment.amount), "status": payment.status}


@router.get("/journal-entries")
async def list_journal_entries(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.journal.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(text("SELECT id, journal_number, posting_date, status, source_module FROM finance.journal_entry ORDER BY posting_date DESC, journal_number LIMIT 100"))
    ).all()
    return [
        {"id": str(r.id), "journal_number": r.journal_number, "posting_date": r.posting_date.isoformat(), "status": r.status, "source_module": r.source_module}
        for r in rows
    ]


@router.post("/journal-entries", status_code=status.HTTP_201_CREATED)
async def create_journal_entry(
    payload: JournalEntryCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.journal.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        entry = await service.create_journal_entry(
            session,
            tenant_id=principal.tenant_id,
            created_by=principal.user_id,
            lines=[line.model_dump() for line in payload.lines],
            **payload.model_dump(exclude={"lines"}),
        )
    except service.FinanceError as exc:
        raise _error(exc)
    except IntegrityError as exc:
        raise _error(exc)
    return {"id": str(entry.id), "journal_number": entry.journal_number, "status": entry.status}


@router.post("/journal-entries/{journal_entry_id}/post")
async def post_journal_entry(
    journal_entry_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.journal.post"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        entry = await service.post_journal_entry(session, journal_entry_id=journal_entry_id, posted_by=principal.user_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Journal entry not found")
    except service.FinanceError as exc:
        raise _error(exc)
    except DBAPIError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc.orig))
    return {"id": str(entry.id), "status": entry.status, "posted_at": entry.posted_at.isoformat() if entry.posted_at else None}


@router.get("/bank-accounts")
async def list_bank_accounts(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.bank_account.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(BankAccount).order_by(BankAccount.bank_name))).scalars().all()
    return [
        {"id": str(row.id), "bank_name": row.bank_name, "account_number_masked": row.account_number_masked, "status": row.status}
        for row in rows
    ]


@router.post("/bank-accounts", status_code=status.HTTP_201_CREATED)
async def create_bank_account(
    payload: BankAccountCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.bank_account.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = BankAccount(tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate bank account reference")
    return {"id": str(row.id), "bank_name": row.bank_name}


@router.get("/bank-reconciliations")
async def list_reconciliations(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.reconciliation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(BankReconciliation).order_by(BankReconciliation.statement_date.desc()))
    ).scalars().all()
    return [
        {
            "id": str(row.id),
            "statement_date": row.statement_date.isoformat(),
            "statement_balance": str(row.statement_balance),
            "book_balance": str(row.book_balance),
            "difference": str(row.difference_amount),
            "status": row.status,
        }
        for row in rows
    ]


@router.post("/bank-reconciliations", status_code=status.HTTP_201_CREATED)
async def create_reconciliation(
    payload: BankReconciliationCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.reconciliation.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_reconciliation(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate reconciliation or invalid reference")
    return {"id": str(row.id), "difference": str(row.difference_amount), "status": row.status}


@router.post("/bank-reconciliations/{reconciliation_id}/reconcile")
async def reconcile_bank_account(
    reconciliation_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.reconciliation.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.reconcile_bank_account(session, reconciliation_id=reconciliation_id)
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reconciliation not found")
    except service.FinanceError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(row.id), "status": row.status}


@router.get("/financial-periods")
async def list_financial_periods(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.period.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(FinancialPeriod).order_by(FinancialPeriod.year.desc(), FinancialPeriod.month.desc()))
    ).scalars().all()
    return [
        {
            "id": str(row.id),
            "accounting_book_id": str(row.accounting_book_id),
            "year": row.year,
            "month": row.month,
            "start_date": row.start_date.isoformat(),
            "end_date": row.end_date.isoformat(),
            "status": row.status,
        }
        for row in rows
    ]


@router.post("/financial-periods", status_code=status.HTTP_201_CREATED)
async def create_financial_period(
    payload: FinancialPeriodCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.period.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_financial_period(
            session, tenant_id=principal.tenant_id, accounting_book_id=payload.accounting_book_id, year=payload.year, month=payload.month
        )
    except (service.FinanceError, IntegrityError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "year": row.year, "month": row.month, "status": row.status}


@router.post("/financial-periods/{period_id}/close")
async def close_financial_period(
    period_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.period.close"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.close_financial_period(session, period_id=period_id, closed_by=principal.user_id)
    except (LookupError, service.FinanceError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.post("/financial-periods/{period_id}/lock")
async def lock_financial_period(
    period_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.period.close"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.lock_financial_period(session, period_id=period_id)
    except (LookupError, service.FinanceError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.post("/financial-periods/{period_id}/reopen")
async def reopen_financial_period(
    period_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.period.reopen"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.reopen_financial_period(session, period_id=period_id, actor_id=principal.user_id)
    except (LookupError, service.FinanceError) as exc:
        raise _error(exc)
    return {"id": str(row.id), "status": row.status}


@router.get("/asset-categories")
async def list_asset_categories(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.asset.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(AssetCategory).order_by(AssetCategory.code))).scalars().all()
    return [{"id": str(r.id), "code": r.code, "name": r.name, "useful_life_months": r.useful_life_months} for r in rows]


@router.post("/asset-categories", status_code=status.HTTP_201_CREATED)
async def create_asset_category(
    payload: AssetCategoryCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.asset.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = await service.create_asset_category(
        session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
    )
    return {"id": str(row.id), "code": row.code}


@router.get("/assets")
async def list_assets(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.asset.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Asset).order_by(Asset.asset_number))).scalars().all()
    return [
        {
            "id": str(r.id),
            "asset_number": r.asset_number,
            "acquisition_cost": str(r.acquisition_cost),
            "accumulated_depreciation": str(r.accumulated_depreciation),
            "status": r.status,
        }
        for r in rows
    ]


@router.post("/assets", status_code=status.HTTP_201_CREATED)
async def create_asset(
    payload: AssetCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.asset.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_asset(
            session, tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump()
        )
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate asset number or invalid reference")
    return {"id": str(row.id), "asset_number": row.asset_number}


@router.post("/assets/depreciation-run", status_code=status.HTTP_201_CREATED)
async def run_depreciation(
    payload: DepreciationRun,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.depreciation.run"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    try:
        rows = await service.run_depreciation(
            session, accounting_book_id=payload.accounting_book_id, financial_period_id=payload.financial_period_id
        )
    except service.FinanceError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return [{"id": str(row.id), "asset_id": str(row.asset_id), "amount": str(row.amount)} for row in rows]


@router.post("/asset-depreciations/{depreciation_id}/post")
async def post_depreciation(
    depreciation_id: uuid.UUID,
    payload: DepreciationPost,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.depreciation.post"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.post_depreciation(
            session, depreciation_id=depreciation_id, journal_entry_id=payload.journal_entry_id
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Depreciation not found")
    except service.FinanceError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return {"id": str(row.id), "status": row.status, "accumulated_amount": str(row.accumulated_amount)}


@router.get("/budgets")
async def list_budgets(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.budget.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Budget).order_by(Budget.created_at.desc()))).scalars().all()
    return [
        {
            "id": str(r.id),
            "accounting_book_id": str(r.accounting_book_id),
            "financial_period_id": str(r.financial_period_id),
            "account_id": str(r.account_id) if r.account_id else None,
            "cost_center_id": str(r.cost_center_id) if r.cost_center_id else None,
            "amount": str(r.amount),
            "status": r.status,
        }
        for r in rows
    ]


@router.post("/budgets", status_code=status.HTTP_201_CREATED)
async def create_budget(
    payload: BudgetCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.budget.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_budget(session, tenant_id=principal.tenant_id, **payload.model_dump())
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate budget bucket or invalid reference")
    return {"id": str(row.id), "amount": str(row.amount)}


@router.get("/budgets/variance")
async def budget_variance(
    accounting_book_id: uuid.UUID,
    financial_period_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.budget.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    return await service.budget_variance(
        session, accounting_book_id=accounting_book_id, financial_period_id=financial_period_id
    )


@router.get("/consolidation-groups")
async def list_consolidation_groups(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.consolidation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(ConsolidationGroup).order_by(ConsolidationGroup.code))).scalars().all()
    return [{"id": str(r.id), "code": r.code, "name": r.name, "status": r.status} for r in rows]


@router.post("/consolidation-groups", status_code=status.HTTP_201_CREATED)
async def create_consolidation_group(
    payload: ConsolidationGroupCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.consolidation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_consolidation_group(session, tenant_id=principal.tenant_id, **payload.model_dump())
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate group code or invalid organization")
    return {"id": str(row.id), "code": row.code}


@router.post("/consolidation-groups/{group_id}/members", status_code=status.HTTP_201_CREATED)
async def add_consolidation_member(
    group_id: uuid.UUID,
    payload: ConsolidationMemberCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.consolidation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.add_group_member(
            session, group_id=group_id, legal_entity_id=payload.legal_entity_id, effective_from=payload.effective_from
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consolidation group not found")
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Member already exists for that date")
    return {"id": str(row.id), "legal_entity_id": str(row.legal_entity_id)}


@router.get("/intercompany-transactions")
async def list_intercompany_transactions(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.consolidation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(IntercompanyTransaction).order_by(IntercompanyTransaction.transaction_date.desc()))
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "from_legal_entity_id": str(r.from_legal_entity_id),
            "to_legal_entity_id": str(r.to_legal_entity_id),
            "transaction_date": r.transaction_date.isoformat(),
            "amount": str(r.amount),
            "status": r.status,
        }
        for r in rows
    ]


@router.post("/intercompany-transactions", status_code=status.HTTP_201_CREATED)
async def create_intercompany_transaction(
    payload: IntercompanyCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.consolidation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_intercompany_transaction(
            session, tenant_id=principal.tenant_id, **payload.model_dump()
        )
    except service.FinanceError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invalid legal entity")
    return {"id": str(row.id), "amount": str(row.amount)}


@router.post("/intercompany-transactions/{transaction_id}/eliminate", status_code=status.HTTP_201_CREATED)
async def eliminate_intercompany(
    transaction_id: uuid.UUID,
    payload: EliminateRequest,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.consolidation.manage"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.eliminate_intercompany(
            session,
            intercompany_transaction_id=transaction_id,
            consolidation_group_id=payload.consolidation_group_id,
            financial_period_id=payload.financial_period_id,
            created_by=principal.user_id,
        )
    except LookupError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intercompany transaction not found")
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An elimination already exists for this group, period and transaction")
    return {"id": str(row.id), "amount": str(row.amount)}


@router.get("/elimination-entries")
async def list_elimination_entries(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.consolidation.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(EliminationEntry).order_by(EliminationEntry.created_at.desc()))).scalars().all()
    return [
        {
            "id": str(r.id),
            "consolidation_group_id": str(r.consolidation_group_id),
            "financial_period_id": str(r.financial_period_id),
            "intercompany_transaction_id": str(r.intercompany_transaction_id) if r.intercompany_transaction_id else None,
            "amount": str(r.amount),
            "status": r.status,
        }
        for r in rows
    ]


@router.get("/tax-codes")
async def list_tax_codes(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.tax.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(TaxCode).order_by(TaxCode.code))).scalars().all()
    return [{"id": str(r.id), "code": r.code, "name": r.name, "status": r.status} for r in rows]


@router.post("/tax-codes", status_code=status.HTTP_201_CREATED)
async def create_tax_code(
    payload: TaxCodeCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.tax.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_tax_code(session, tenant_id=principal.tenant_id, **payload.model_dump())
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate tax code")
    return {"id": str(row.id), "code": row.code}


@router.get("/tax-codes/{tax_code_id}/rules")
async def list_tax_rules(
    tax_code_id: uuid.UUID,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.tax.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(
            select(TaxRule).where(TaxRule.tax_code_id == tax_code_id).order_by(TaxRule.effective_from, TaxRule.calculation_order)
        )
    ).scalars().all()
    return [
        {"id": str(r.id), "rate": str(r.rate), "calculation_order": r.calculation_order, "effective_from": r.effective_from.isoformat()}
        for r in rows
    ]


@router.post("/tax-codes/{tax_code_id}/rules", status_code=status.HTTP_201_CREATED)
async def create_tax_rule(
    tax_code_id: uuid.UUID,
    payload: TaxRuleCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.tax.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_tax_rule(session, tenant_id=principal.tenant_id, tax_code_id=tax_code_id, **payload.model_dump())
    except service.FinanceError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A rule already exists for that code, date and order")
    return {"id": str(row.id), "rate": str(row.rate)}


@router.post("/tax-rules/{tax_rule_id}/components", status_code=status.HTTP_201_CREATED)
async def create_tax_component(
    tax_rule_id: uuid.UUID,
    payload: TaxComponentCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.tax.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    try:
        row = await service.create_tax_component(session, tenant_id=principal.tenant_id, tax_rule_id=tax_rule_id, **payload.model_dump())
    except service.FinanceError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate component order or invalid tax code")
    return {"id": str(row.id), "calculation_order": row.calculation_order}


@router.post("/accounting-books", status_code=status.HTTP_201_CREATED)
async def create_accounting_book(
    payload: AccountingBookCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.account.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    existing = (
        await session.execute(
            select(AccountingBook).where(
                AccountingBook.tenant_id == principal.tenant_id,
                AccountingBook.legal_entity_id == payload.legal_entity_id,
                AccountingBook.code == payload.code,
            )
        )
    ).scalars().first()
    if existing is not None:
        return {"id": str(existing.id), "code": existing.code, "name": existing.name, "status": existing.status}

    row = AccountingBook(
        tenant_id=principal.tenant_id,
        legal_entity_id=payload.legal_entity_id,
        code=payload.code,
        name=payload.name,
        book_type="operational",
        status="active",
        created_by=principal.user_id,
    )
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate accounting book code")
    return {"id": str(row.id), "code": row.code, "name": row.name, "status": row.status}


@router.get("/accounting-books")
async def list_accounting_books(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.journal.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (
        await session.execute(select(AccountingBook).order_by(AccountingBook.code))
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "code": r.code,
            "name": r.name,
            "status": r.status,
            "book_type": r.book_type,
            "legal_entity_id": str(r.legal_entity_id),
        }
        for r in rows
        if r.status == "active"
    ]


@router.get("/accounts")
async def list_accounts(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.account.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(Account).order_by(Account.code))).scalars().all()
    return [
        {"id": str(r.id), "code": r.code, "name": r.name, "account_type": r.account_type, "status": r.status}
        for r in rows
    ]


@router.post("/accounts", status_code=status.HTTP_201_CREATED)
async def create_account(
    payload: AccountCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.account.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = Account(tenant_id=principal.tenant_id, created_by=principal.user_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate account code or invalid parent")
    return {"id": str(row.id), "code": row.code}


@router.get("/cost-centers")
async def list_cost_centers(
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.cost_center.read"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> list[dict]:
    rows = (await session.execute(select(CostCenter).order_by(CostCenter.code))).scalars().all()
    return [
        {"id": str(r.id), "code": r.code, "name": r.name, "property_id": str(r.property_id) if r.property_id else None}
        for r in rows
    ]


@router.post("/cost-centers", status_code=status.HTTP_201_CREATED)
async def create_cost_center(
    payload: CostCenterCreate,
    principal: Annotated[TenantPrincipal, Depends(require_permission("finance.cost_center.create"))],
    session: Annotated[AsyncSession, Depends(get_tenant_session)],
) -> dict:
    row = CostCenter(tenant_id=principal.tenant_id, **payload.model_dump())
    session.add(row)
    try:
        await session.flush()
    except IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate cost centre code or invalid reference")
    return {"id": str(row.id), "code": row.code}
