"""Finance models - foundation (DB-11, part 1)."""
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class AccountingBook(Base):
    __tablename__ = "accounting_book"
    __table_args__ = (
        UniqueConstraint("tenant_id", "legal_entity_id", "code", name="uq_accounting_book_code"),
        UniqueConstraint("tenant_id", "id", name="uq_accounting_book_tenant_id"),
        CheckConstraint("book_type IN ('operational','consolidation','intercompany')", name="ck_accounting_book_type"),
        CheckConstraint("status IN ('active','inactive')", name="ck_accounting_book_status"),
        Index("ix_accounting_book_entity", "tenant_id", "legal_entity_id"),
        Index("ix_accounting_book_code", "tenant_id", "legal_entity_id", "code"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    book_type: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FinancialPeriod(Base):
    __tablename__ = "financial_period"
    __table_args__ = (
        UniqueConstraint("tenant_id", "accounting_book_id", "year", "month", name="uq_financial_period"),
        UniqueConstraint("tenant_id", "id", name="uq_financial_period_tenant_id"),
        UniqueConstraint("tenant_id", "accounting_book_id", "id", name="uq_financial_period_scope_id"),
        CheckConstraint("month BETWEEN 1 AND 12", name="ck_financial_period_month"),
        CheckConstraint(
            "start_date <= end_date AND EXTRACT(YEAR FROM start_date) = year AND EXTRACT(MONTH FROM start_date) = month",
            name="ck_financial_period_dates",
        ),
        CheckConstraint("status = 'open' OR (closed_at IS NOT NULL AND closed_by IS NOT NULL)", name="ck_period_close"),
        CheckConstraint("status IN ('open','closed','locked')", name="ck_financial_period_status"),
        Index("ix_financial_period_book", "tenant_id", "accounting_book_id", "year", "month"),
        Index("ix_financial_period_status", "tenant_id", "status"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    accounting_book_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    year: Mapped[int] = mapped_column(Integer)
    month: Mapped[int] = mapped_column(Integer)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'open'"))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Account(Base):
    __tablename__ = "account"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_account_code"),
        UniqueConstraint("tenant_id", "id", name="uq_account_tenant_id"),
        CheckConstraint("parent_account_id <> id", name="ck_account_no_self_parent"),
        CheckConstraint("account_type IN ('asset','liability','equity','revenue','expense')", name="ck_account_type"),
        CheckConstraint("status IN ('active','inactive')", name="ck_account_status"),
        Index("ix_account_parent", "tenant_id", "parent_account_id"),
        Index("ix_account_code", "tenant_id", "code"),
        Index("ix_account_type", "tenant_id", "account_type"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    parent_account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    account_type: Mapped[str] = mapped_column(String(30))
    is_control: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CostCenter(Base):
    __tablename__ = "cost_center"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_cost_center_code"),
        UniqueConstraint("tenant_id", "id", name="uq_cost_center_tenant_id"),
        Index("ix_cost_center_property", "tenant_id", "property_id"),
        Index("ix_cost_center_code", "tenant_id", "code"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    department_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DepositPolicy(Base):
    __tablename__ = "deposit_policy"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_deposit_policy_code"),
        UniqueConstraint("tenant_id", "id", name="uq_deposit_policy_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_deposit_policy_status"),
        Index("ix_deposit_policy_code", "tenant_id", "code"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    recognition_rule: Mapped[str] = mapped_column(String(40))
    is_liability: Mapped[bool] = mapped_column(Boolean)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TaxCode(Base):
    __tablename__ = "tax_code"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_tax_code_code"),
        UniqueConstraint("tenant_id", "id", name="uq_tax_code_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_tax_code_status"),
        Index("ix_tax_code_code", "tenant_id", "code"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TaxRule(Base):
    __tablename__ = "tax_rule"
    __table_args__ = (
        UniqueConstraint("tenant_id", "tax_code_id", "effective_from", "calculation_order", name="uq_tax_rule"),
        UniqueConstraint("tenant_id", "id", name="uq_tax_rule_tenant_id"),
        CheckConstraint("rate >= 0", name="ck_tax_rule_rate"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_tax_rule_dates"),
        CheckConstraint("status IN ('active','inactive')", name="ck_tax_rule_status"),
        Index("ix_tax_rule_code", "tenant_id", "tax_code_id", "effective_from"),
        Index("ix_tax_rule_effective", "tenant_id", "effective_from", "effective_to"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    tax_code_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    rate: Mapped[Decimal] = mapped_column(Numeric(12, 6))
    calculation_order: Mapped[int] = mapped_column(Integer)
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TaxComponent(Base):
    __tablename__ = "tax_component"
    __table_args__ = (
        UniqueConstraint("tenant_id", "tax_rule_id", "calculation_order", name="uq_tax_component"),
        CheckConstraint("calculation_order > 0", name="ck_tax_component_order"),
        Index("ix_tax_component_rule", "tenant_id", "tax_rule_id", "calculation_order"),
        Index("ix_tax_component_code", "tenant_id", "component_tax_code_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    tax_rule_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    component_tax_code_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    calculation_order: Mapped[int] = mapped_column(Integer)
    base_includes_prior_components: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class JournalEntry(Base):
    __tablename__ = "journal_entry"
    __table_args__ = (
        UniqueConstraint("tenant_id", "accounting_book_id", "journal_number", name="uq_journal_number"),
        UniqueConstraint("tenant_id", "source_module", "idempotency_key", name="uq_journal_idempotency"),
        UniqueConstraint("tenant_id", "id", name="uq_journal_entry_tenant_id"),
        UniqueConstraint("tenant_id", "accounting_book_id", "id", name="uq_journal_entry_scope_id"),
        CheckConstraint("status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL)", name="ck_journal_post"),
        CheckConstraint("reversal_of_journal_entry_id <> id", name="ck_journal_no_self_reversal"),
        CheckConstraint("status IN ('draft','posted','reversed')", name="ck_journal_entry_status"),
        Index("ix_journal_book_date", "tenant_id", "accounting_book_id", "posting_date"),
        Index("ix_journal_period", "tenant_id", "financial_period_id"),
        Index("ix_journal_source", "tenant_id", "source_module", "source_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    accounting_book_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    financial_period_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    journal_number: Mapped[str] = mapped_column(String(40))
    posting_date: Mapped[date] = mapped_column(Date)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_module: Mapped[str] = mapped_column(String(40))
    source_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    reversal_of_journal_entry_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    posted_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class JournalLine(Base):
    __tablename__ = "journal_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "journal_entry_id", "line_no", name="uq_journal_line"),
        UniqueConstraint("tenant_id", "id", name="uq_journal_line_tenant_id"),
        CheckConstraint(
            "debit_amount >= 0 AND credit_amount >= 0 AND ((debit_amount > 0 AND credit_amount = 0) OR (credit_amount > 0 AND debit_amount = 0))",
            name="ck_journal_line_balance",
        ),
        CheckConstraint("tax_code_id IS NULL OR (tax_rate IS NOT NULL AND tax_rate >= 0)", name="ck_journal_line_tax"),
        Index("ix_journal_line_entry", "tenant_id", "journal_entry_id", "line_no"),
        Index("ix_journal_line_account", "tenant_id", "account_id", "created_at"),
        Index("ix_journal_line_cost_center", "tenant_id", "cost_center_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    accounting_book_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    journal_entry_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    line_no: Mapped[int] = mapped_column(Integer)
    account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    cost_center_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    department_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    debit_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    credit_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    tax_code_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    tax_rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 6), nullable=True)
    tax_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ApInvoice(Base):
    __tablename__ = "ap_invoice"
    __table_args__ = (
        UniqueConstraint("tenant_id", "supplier_id", "invoice_number", name="uq_ap_invoice_number"),
        UniqueConstraint("tenant_id", "id", name="uq_ap_invoice_tenant_id"),
        CheckConstraint("due_date IS NULL OR due_date >= invoice_date", name="ck_ap_invoice_dates"),
        CheckConstraint("total_amount >= 0 AND balance_amount >= 0 AND balance_amount <= total_amount", name="ck_ap_invoice_amounts"),
        CheckConstraint("status IN ('open','partially_paid','paid','void')", name="ck_ap_invoice_status"),
        Index("ix_ap_invoice_supplier", "tenant_id", "supplier_id"),
        Index("ix_ap_invoice_book", "tenant_id", "accounting_book_id", "invoice_date"),
        Index("ix_ap_invoice_status", "tenant_id", "status"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accounting_book_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    invoice_number: Mapped[str] = mapped_column(String(80))
    invoice_date: Mapped[date] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    balance_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'open'"))
    journal_entry_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ArInvoice(Base):
    __tablename__ = "ar_invoice"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "invoice_number", name="uq_ar_invoice_number"),
        UniqueConstraint("tenant_id", "id", name="uq_ar_invoice_tenant_id"),
        CheckConstraint("due_date IS NULL OR due_date >= invoice_date", name="ck_ar_invoice_dates"),
        CheckConstraint("total_amount >= 0 AND balance_amount >= 0 AND balance_amount <= total_amount", name="ck_ar_invoice_amounts"),
        CheckConstraint("status IN ('open','partially_paid','paid','void')", name="ck_ar_invoice_status"),
        Index("ix_ar_invoice_property", "tenant_id", "property_id", "invoice_date"),
        Index("ix_ar_invoice_folio", "tenant_id", "folio_id"),
        Index("ix_ar_invoice_status", "tenant_id", "status"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accounting_book_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    folio_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    customer_type: Mapped[str] = mapped_column(String(30))
    invoice_number: Mapped[str] = mapped_column(String(80))
    invoice_date: Mapped[date] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    balance_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'open'"))
    journal_entry_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BankAccount(Base):
    __tablename__ = "bank_account"
    __table_args__ = (
        UniqueConstraint("tenant_id", "legal_entity_id", "account_number_masked", name="uq_bank_account_number"),
        UniqueConstraint("tenant_id", "id", name="uq_bank_account_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_bank_account_status"),
        Index("ix_bank_account_entity", "tenant_id", "legal_entity_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    bank_name: Mapped[str] = mapped_column(String(160))
    account_number_masked: Mapped[str] = mapped_column(String(40))
    account_type: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Payment(Base):
    __tablename__ = "payment"
    __table_args__ = (
        UniqueConstraint("tenant_id", "source_module", "idempotency_key", name="uq_payment_idempotency"),
        UniqueConstraint("tenant_id", "id", name="uq_payment_tenant_id"),
        CheckConstraint("amount > 0", name="ck_payment_amount"),
        CheckConstraint(
            "(payment_type IN ('ap','refund') AND direction = 'outbound') OR (payment_type IN ('ar','deposit') AND direction = 'inbound')",
            name="ck_payment_direction",
        ),
        CheckConstraint("status <> 'posted' OR journal_entry_id IS NOT NULL", name="ck_payment_post"),
        CheckConstraint("status IN ('draft','approved','posted','void')", name="ck_payment_status"),
        Index("ix_payment_entity", "tenant_id", "legal_entity_id", "paid_at"),
        Index("ix_payment_supplier", "tenant_id", "supplier_id"),
        Index("ix_payment_source", "tenant_id", "source_module", "source_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    payment_type: Mapped[str] = mapped_column(String(20))
    direction: Mapped[str] = mapped_column(String(20))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    bank_account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    folio_payment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    accounting_book_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    journal_entry_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    source_module: Mapped[str] = mapped_column(String(40))
    source_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(120))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PaymentAllocation(Base):
    __tablename__ = "payment_allocation"
    __table_args__ = (
        CheckConstraint(
            "(ap_invoice_id IS NOT NULL AND ar_invoice_id IS NULL) OR (ap_invoice_id IS NULL AND ar_invoice_id IS NOT NULL)",
            name="ck_allocation_target",
        ),
        CheckConstraint("amount > 0", name="ck_allocation_amount"),
        Index("ix_allocation_payment", "tenant_id", "payment_id"),
        Index("ix_allocation_ap", "tenant_id", "ap_invoice_id"),
        Index("ix_allocation_ar", "tenant_id", "ar_invoice_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    payment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    ap_invoice_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    ar_invoice_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    allocated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BankReconciliation(Base):
    __tablename__ = "bank_reconciliation"
    __table_args__ = (
        UniqueConstraint("tenant_id", "bank_account_id", "statement_date", name="uq_bank_reconciliation"),
        CheckConstraint("difference_amount = statement_balance - book_balance", name="ck_bank_reconciliation_difference"),
        CheckConstraint("status IN ('draft','reconciled','disputed')", name="ck_bank_reconciliation_status"),
        Index("ix_reconciliation_account", "tenant_id", "bank_account_id", "statement_date"),
        Index("ix_reconciliation_period", "tenant_id", "financial_period_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    bank_account_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    financial_period_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    statement_date: Mapped[date] = mapped_column(Date)
    statement_balance: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    book_balance: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    difference_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Budget(Base):
    __tablename__ = "budget"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_budget_amount"),
        CheckConstraint("status IN ('draft','approved','closed')", name="ck_budget_status"),
        Index("ix_budget_book", "tenant_id", "accounting_book_id"),
        Index("ix_budget_period", "tenant_id", "financial_period_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    accounting_book_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    financial_period_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    cost_center_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AssetCategory(Base):
    __tablename__ = "asset_category"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_asset_category_code"),
        UniqueConstraint("tenant_id", "id", name="uq_asset_category_tenant_id"),
        CheckConstraint("useful_life_months >= 0", name="ck_asset_category_life"),
        CheckConstraint("depreciation_method IN ('straight_line','none')", name="ck_asset_category_method"),
        CheckConstraint("status IN ('active','inactive')", name="ck_asset_category_status"),
        Index("ix_asset_category_code", "tenant_id", "code"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    useful_life_months: Mapped[int] = mapped_column(Integer)
    depreciation_method: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Asset(Base):
    __tablename__ = "asset"
    __table_args__ = (
        UniqueConstraint("tenant_id", "asset_number", name="uq_asset_number"),
        UniqueConstraint("tenant_id", "id", name="uq_asset_tenant_id"),
        CheckConstraint(
            "acquisition_cost >= 0 AND accumulated_depreciation >= 0 AND accumulated_depreciation <= acquisition_cost",
            name="ck_asset_costs",
        ),
        CheckConstraint("status IN ('in_service','disposed','written_off')", name="ck_asset_status"),
        Index("ix_asset_category", "tenant_id", "category_id"),
        Index("ix_asset_property", "tenant_id", "property_id"),
        Index("ix_asset_book", "tenant_id", "accounting_book_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    asset_number: Mapped[str] = mapped_column(String(60))
    category_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accounting_book_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    acquisition_date: Mapped[date] = mapped_column(Date)
    acquisition_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    accumulated_depreciation: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'in_service'"))
    journal_entry_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AssetDepreciation(Base):
    __tablename__ = "asset_depreciation"
    __table_args__ = (
        UniqueConstraint("tenant_id", "asset_id", "financial_period_id", name="uq_asset_depreciation"),
        UniqueConstraint("tenant_id", "id", name="uq_asset_depreciation_tenant_id"),
        CheckConstraint("amount > 0 AND accumulated_amount >= amount", name="ck_depreciation_amount"),
        CheckConstraint("status <> 'posted' OR (journal_entry_id IS NOT NULL AND posted_at IS NOT NULL)", name="ck_depreciation_post"),
        CheckConstraint("status IN ('planned','posted','reversed')", name="ck_depreciation_status"),
        Index("ix_depreciation_asset", "tenant_id", "asset_id", "financial_period_id"),
        Index("ix_depreciation_period", "tenant_id", "financial_period_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    financial_period_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    accumulated_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    journal_entry_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'planned'"))
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ConsolidationGroup(Base):
    __tablename__ = "consolidation_group"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_consolidation_group_code"),
        UniqueConstraint("tenant_id", "id", name="uq_consolidation_group_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_consolidation_group_status"),
        Index("ix_consolidation_group_org", "tenant_id", "organization_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ConsolidationGroupMember(Base):
    __tablename__ = "consolidation_group_member"
    __table_args__ = (
        UniqueConstraint("tenant_id", "consolidation_group_id", "legal_entity_id", "effective_from", name="uq_group_member"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_group_member_dates"),
        Index("ix_group_member_group", "tenant_id", "consolidation_group_id"),
        Index("ix_group_member_entity", "tenant_id", "legal_entity_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    consolidation_group_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IntercompanyTransaction(Base):
    __tablename__ = "intercompany_transaction"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_intercompany_transaction_tenant_id"),
        CheckConstraint("from_legal_entity_id <> to_legal_entity_id", name="ck_intercompany_entities"),
        CheckConstraint("amount > 0", name="ck_intercompany_amount"),
        CheckConstraint("status IN ('draft','posted','eliminated')", name="ck_intercompany_status"),
        Index("ix_intercompany_from", "tenant_id", "from_legal_entity_id", "transaction_date"),
        Index("ix_intercompany_to", "tenant_id", "to_legal_entity_id", "transaction_date"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    from_legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    to_legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    transaction_date: Mapped[date] = mapped_column(Date)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    journal_entry_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EliminationEntry(Base):
    __tablename__ = "elimination_entry"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_elimination_amount"),
        CheckConstraint("status IN ('draft','posted','reversed')", name="ck_elimination_status"),
        Index("ix_elimination_group", "tenant_id", "consolidation_group_id", "financial_period_id"),
        Index("ix_elimination_intercompany", "tenant_id", "intercompany_transaction_id"),
        {"schema": "finance"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    consolidation_group_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    financial_period_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    intercompany_transaction_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    journal_entry_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
