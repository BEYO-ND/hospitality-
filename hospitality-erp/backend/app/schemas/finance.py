"""Finance AP/AR schemas."""
import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import ApiModel


class AccountingBookCreate(ApiModel):
    legal_entity_id: uuid.UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)


class ApInvoiceCreate(ApiModel):
    property_id: uuid.UUID
    legal_entity_id: uuid.UUID
    accounting_book_id: uuid.UUID
    supplier_id: uuid.UUID
    invoice_number: str
    invoice_date: date
    due_date: date | None = None
    total_amount: Decimal = Field(ge=0)
    journal_entry_id: uuid.UUID | None = None


class ArInvoiceCreate(ApiModel):
    property_id: uuid.UUID
    legal_entity_id: uuid.UUID
    accounting_book_id: uuid.UUID
    customer_type: str
    invoice_number: str
    invoice_date: date
    due_date: date | None = None
    total_amount: Decimal = Field(ge=0)
    folio_id: uuid.UUID | None = None
    journal_entry_id: uuid.UUID | None = None


class AllocationCreate(ApiModel):
    kind: str
    invoice_id: uuid.UUID
    amount: Decimal = Field(gt=0)


class PaymentCreate(ApiModel):
    legal_entity_id: uuid.UUID
    payment_type: str
    amount: Decimal = Field(gt=0)
    paid_at: datetime
    source_module: str
    idempotency_key: str
    bank_account_id: uuid.UUID | None = None
    supplier_id: uuid.UUID | None = None
    folio_payment_id: uuid.UUID | None = None
    accounting_book_id: uuid.UUID | None = None
    allocations: list[AllocationCreate] = []


class JournalLineCreate(ApiModel):
    account_id: uuid.UUID
    debit_amount: Decimal = Field(default=Decimal("0"), ge=0)
    credit_amount: Decimal = Field(default=Decimal("0"), ge=0)
    cost_center_id: uuid.UUID | None = None
    tax_code_id: uuid.UUID | None = None
    tax_rate: Decimal | None = Field(default=None, ge=0)
    description: str | None = None


class JournalEntryCreate(ApiModel):
    accounting_book_id: uuid.UUID
    financial_period_id: uuid.UUID
    posting_date: date
    source_module: str
    idempotency_key: str
    description: str | None = None
    lines: list[JournalLineCreate] = Field(min_length=2)


class BankAccountCreate(ApiModel):
    legal_entity_id: uuid.UUID
    bank_name: str = Field(min_length=1, max_length=160)
    account_number_masked: str = Field(min_length=1, max_length=40)
    account_type: str = "checking"


class BankReconciliationCreate(ApiModel):
    bank_account_id: uuid.UUID
    financial_period_id: uuid.UUID
    statement_date: date
    statement_balance: Decimal
    book_balance: Decimal
    notes: str | None = None


class FinancialPeriodCreate(ApiModel):
    accounting_book_id: uuid.UUID
    year: int
    month: int


class AssetCategoryCreate(ApiModel):
    code: str
    name: str
    useful_life_months: int = Field(ge=1)
    depreciation_method: str = "straight_line"


class AssetCreate(ApiModel):
    asset_number: str
    category_id: uuid.UUID
    legal_entity_id: uuid.UUID
    accounting_book_id: uuid.UUID
    acquisition_date: date
    acquisition_cost: Decimal = Field(ge=0)
    property_id: uuid.UUID | None = None


class DepreciationRun(ApiModel):
    accounting_book_id: uuid.UUID
    financial_period_id: uuid.UUID


class DepreciationPost(ApiModel):
    journal_entry_id: uuid.UUID


class BudgetCreate(ApiModel):
    accounting_book_id: uuid.UUID
    financial_period_id: uuid.UUID
    amount: Decimal = Field(ge=0)
    cost_center_id: uuid.UUID | None = None
    account_id: uuid.UUID | None = None


class ConsolidationGroupCreate(ApiModel):
    organization_id: uuid.UUID
    code: str
    name: str


class ConsolidationMemberCreate(ApiModel):
    legal_entity_id: uuid.UUID
    effective_from: date


class IntercompanyCreate(ApiModel):
    from_legal_entity_id: uuid.UUID
    to_legal_entity_id: uuid.UUID
    transaction_date: date
    amount: Decimal = Field(gt=0)
    property_id: uuid.UUID | None = None
    description: str | None = None


class EliminateRequest(ApiModel):
    consolidation_group_id: uuid.UUID
    financial_period_id: uuid.UUID


class TaxCodeCreate(ApiModel):
    code: str
    name: str
    description: str | None = None


class TaxRuleCreate(ApiModel):
    rate: Decimal = Field(ge=0)
    calculation_order: int = Field(default=1, ge=1)
    effective_from: date
    effective_to: date | None = None


class TaxComponentCreate(ApiModel):
    component_tax_code_id: uuid.UUID
    calculation_order: int = Field(default=1, ge=1)
    base_includes_prior_components: bool = False


class AccountCreate(ApiModel):
    code: str
    name: str
    account_type: str
    parent_account_id: uuid.UUID | None = None
    is_control: bool = False


class CostCenterCreate(ApiModel):
    code: str
    name: str
    property_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
