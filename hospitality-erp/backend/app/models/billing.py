"""SaaS billing models (DB-14). Separate ledger from hotel accounting."""
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CHAR,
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

ZERO_UUID = "00000000-0000-0000-0000-000000000000"


class BillingPeriod(Base):
    __tablename__ = "billing_period"
    __table_args__ = (
        UniqueConstraint("tenant_id", "year", "month", name="uq_billing_period"),
        UniqueConstraint("tenant_id", "id", name="uq_billing_period_tenant_id"),
        CheckConstraint("month BETWEEN 1 AND 12", name="ck_billing_period_month"),
        CheckConstraint("status <> 'locked' OR locked_at IS NOT NULL", name="ck_billing_period_lock"),
        CheckConstraint(
            "status <> 'closed' OR (closed_at IS NOT NULL AND closed_by IS NOT NULL)", name="ck_billing_period_close"
        ),
        CheckConstraint("status IN ('open','locked','closed')", name="ck_billing_period_status"),
        Index("ix_billing_period_tenant", "tenant_id", "year", "month"),
        {"schema": "billing"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    year: Mapped[int] = mapped_column(Integer)
    month: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'open'"))
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UsageRate(Base):
    __tablename__ = "usage_rate"
    __table_args__ = (
        Index(
            f"uq_usage_rate__tenant_id__metric_id__property_id__effective_from",
            "tenant_id",
            "metric_id",
            text(f"COALESCE(property_id, '{ZERO_UUID}'::uuid)"),
            "effective_from",
            unique=True,
        ),
        UniqueConstraint("tenant_id", "id", name="uq_usage_rate_tenant_id"),
        CheckConstraint("unit_price_amount >= 0", name="ck_usage_rate_amount"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_usage_rate_dates"),
        CheckConstraint("status IN ('active','inactive')", name="ck_usage_rate_status"),
        Index("ix_usage_rate_metric", "tenant_id", "metric_id", "effective_from"),
        Index("ix_usage_rate_property", "tenant_id", "property_id"),
        {"schema": "billing"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    metric_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("platform.usage_metric.id"))
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    unit_price_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UsageRecord(Base):
    __tablename__ = "usage_record"
    __table_args__ = (
        UniqueConstraint("tenant_id", "event_id", name="uq_usage_record_event"),
        UniqueConstraint("tenant_id", "id", name="uq_usage_record_tenant_id"),
        CheckConstraint("quantity > 0", name="ck_usage_record_quantity"),
        CheckConstraint("status <> 'excluded' OR exclusion_reason IS NOT NULL", name="ck_usage_record_exclude"),
        CheckConstraint(
            "status IN ('captured','aggregated','billed','excluded','credited')", name="ck_usage_record_status"
        ),
        Index("ix_usage_record_event", "tenant_id", "event_id"),
        Index("ix_usage_record_period_metric", "tenant_id", "billing_period_id", "metric_id"),
        Index("ix_usage_record_property", "tenant_id", "property_id", "occurred_at"),
        {"schema": "billing"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    billing_period_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    metric_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("platform.usage_metric.id"))
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    event_type: Mapped[str] = mapped_column(String(120))
    aggregate_type: Mapped[str] = mapped_column(String(80))
    aggregate_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("1"))
    unit: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'captured'"))
    exclusion_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UsageSummary(Base):
    __tablename__ = "usage_summary"
    __table_args__ = (
        Index(
            "uq_usage_summary__tenant_id__billing_period_id__property_id__metric_id",
            "tenant_id",
            "billing_period_id",
            text(f"COALESCE(property_id, '{ZERO_UUID}'::uuid)"),
            "metric_id",
            unique=True,
        ),
        UniqueConstraint("tenant_id", "id", name="uq_usage_summary_tenant_id"),
        CheckConstraint(
            "event_count >= 0 AND quantity >= 0 AND rate_snapshot >= 0 AND amount >= 0", name="ck_usage_summary_totals"
        ),
        CheckConstraint(
            "status IN ('draft','finalized','billed','credited')", name="ck_usage_summary_finalize"
        ),
        CheckConstraint(
            "status NOT IN ('billed','credited') OR (finalized_at IS NOT NULL AND billed_at IS NOT NULL)",
            name="ck_usage_summary_billed",
        ),
        Index("ix_usage_summary_period", "tenant_id", "billing_period_id", "status"),
        Index("ix_usage_summary_metric", "tenant_id", "metric_id", "billing_period_id"),
        Index("ix_usage_summary_property", "tenant_id", "property_id", "billing_period_id"),
        {"schema": "billing"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    billing_period_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    metric_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("platform.usage_metric.id"))
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    usage_rate_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    event_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    unit: Mapped[str] = mapped_column(String(40))
    rate_snapshot: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    billed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UsageAdjustment(Base):
    __tablename__ = "usage_adjustment"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_usage_adjustment_tenant_id"),
        CheckConstraint("delta_quantity <> 0 OR amount <> 0", name="ck_usage_adjustment_nonzero"),
        CheckConstraint("status <> 'applied' OR applied_invoice_line_id IS NOT NULL", name="ck_usage_adjustment_applied"),
        CheckConstraint("status IN ('draft','applied','reversed')", name="ck_usage_adjustment_status"),
        Index("ix_usage_adjustment_summary", "tenant_id", "usage_summary_id"),
        Index("ix_usage_adjustment_line", "tenant_id", "applied_invoice_line_id"),
        {"schema": "billing"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    usage_summary_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    delta_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    applied_invoice_line_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SaasTaxRule(Base):
    __tablename__ = "saas_tax_rule"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", "effective_from", name="uq_saas_tax_rule"),
        UniqueConstraint("tenant_id", "id", name="uq_saas_tax_rule_tenant_id"),
        CheckConstraint("rate >= 0", name="ck_saas_tax_rate"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_saas_tax_dates"),
        CheckConstraint("status IN ('active','inactive')", name="ck_saas_tax_rule_status"),
        Index("ix_saas_tax_rule_code", "tenant_id", "code", "effective_from"),
        {"schema": "billing"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    rate: Mapped[Decimal] = mapped_column(Numeric(12, 6))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SaasInvoice(Base):
    __tablename__ = "saas_invoice"
    __table_args__ = (
        UniqueConstraint("tenant_id", "invoice_number", name="uq_saas_invoice_number"),
        UniqueConstraint("tenant_id", "id", name="uq_saas_invoice_tenant_id"),
        UniqueConstraint("tenant_id", "billing_period_id", "id", name="uq_saas_invoice_scope_id"),
        CheckConstraint("invoice_type IN ('regular','adjustment','credit')", name="ck_saas_invoice_type"),
        CheckConstraint("due_date IS NULL OR due_date >= issue_date", name="ck_saas_invoice_dates"),
        CheckConstraint(
            "subtotal_amount >= 0 AND tax_amount >= 0 AND amount_paid >= 0 "
            "AND total_amount = subtotal_amount + tax_amount "
            "AND balance_amount = total_amount - amount_paid AND balance_amount >= 0",
            name="ck_saas_invoice_amounts",
        ),
        CheckConstraint("status = 'draft' OR issued_at IS NOT NULL", name="ck_saas_invoice_issue"),
        CheckConstraint("status <> 'paid' OR (paid_at IS NOT NULL AND balance_amount = 0)", name="ck_saas_invoice_paid"),
        CheckConstraint("status <> 'void' OR voided_at IS NOT NULL", name="ck_saas_invoice_void"),
        CheckConstraint(
            "status IN ('draft','issued','partially_paid','paid','overdue','void','written_off')",
            name="ck_saas_invoice_status",
        ),
        Index("ix_saas_invoice_period", "tenant_id", "billing_period_id", "status"),
        Index("ix_saas_invoice_subscription", "tenant_id", "subscription_id", "issue_date"),
        Index("ix_saas_invoice_status", "tenant_id", "status", "due_date"),
        {"schema": "billing"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    subscription_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    billing_period_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    invoice_number: Mapped[str] = mapped_column(String(60))
    invoice_type: Mapped[str] = mapped_column(String(30), server_default=text("'regular'"))
    issue_date: Mapped[date] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    subtotal_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    amount_paid: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    balance_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SaasInvoiceLine(Base):
    __tablename__ = "saas_invoice_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_saas_invoice_line_tenant_id"),
        UniqueConstraint("tenant_id", "invoice_id", "line_no", name="uq_saas_invoice_line"),
        CheckConstraint(
            "line_type IN ('base','property_fee','module_fee','usage','usage_adjustment','credit','manual_adjustment')",
            name="ck_saas_invoice_line_type",
        ),
        CheckConstraint(
            "quantity >= 0 AND unit_rate >= 0 AND tax_rate >= 0 AND tax_amount >= 0", name="ck_saas_invoice_line_totals"
        ),
        CheckConstraint(
            "service_end_date IS NULL OR service_start_date IS NULL OR service_end_date >= service_start_date",
            name="ck_saas_invoice_line_service_dates",
        ),
        Index("ix_saas_invoice_line_invoice", "tenant_id", "invoice_id", "line_no"),
        Index("ix_saas_invoice_line_property", "tenant_id", "source_property_id"),
        Index("ix_saas_invoice_line_usage", "tenant_id", "usage_summary_id"),
        {"schema": "billing"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    invoice_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    line_no: Mapped[int] = mapped_column(Integer)
    line_type: Mapped[str] = mapped_column(String(30))
    description: Mapped[str] = mapped_column(String(255))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("1"))
    unit_rate: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    tax_rule_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(12, 6), server_default=text("0"))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    source_property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    source_module_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    usage_summary_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    service_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    service_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SaasPayment(Base):
    __tablename__ = "saas_payment"
    __table_args__ = (
        UniqueConstraint("tenant_id", "payment_number", name="uq_saas_payment_number"),
        UniqueConstraint("tenant_id", "id", name="uq_saas_payment_tenant_id"),
        CheckConstraint("amount > 0", name="ck_saas_payment_amount"),
        CheckConstraint(
            "status NOT IN ('succeeded','reconciled','refunded') OR paid_at IS NOT NULL", name="ck_saas_payment_settled"
        ),
        CheckConstraint("status <> 'failed' OR failure_reason IS NOT NULL", name="ck_saas_payment_failure"),
        CheckConstraint("status IN ('pending','succeeded','failed','refunded','reconciled')", name="ck_saas_payment_status"),
        Index("ix_saas_payment_tenant_status", "tenant_id", "status", "paid_at"),
        Index("ix_saas_payment_provider", "tenant_id", "provider", "provider_reference"),
        {"schema": "billing"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    payment_number: Mapped[str] = mapped_column(String(60))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    method: Mapped[str] = mapped_column(String(30))
    provider: Mapped[str] = mapped_column(String(40))
    provider_reference: Mapped[str | None] = mapped_column(String(160), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SaasPaymentAllocation(Base):
    __tablename__ = "saas_payment_allocation"
    __table_args__ = (
        UniqueConstraint("tenant_id", "payment_id", "invoice_id", name="uq_payment_allocation"),
        UniqueConstraint("tenant_id", "id", name="uq_saas_payment_allocation_tenant_id"),
        CheckConstraint("amount > 0", name="ck_saas_payment_allocation_amount"),
        Index("ix_payment_allocation_payment", "tenant_id", "payment_id"),
        Index("ix_payment_allocation_invoice", "tenant_id", "invoice_id"),
        {"schema": "billing"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    payment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    invoice_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    allocated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
