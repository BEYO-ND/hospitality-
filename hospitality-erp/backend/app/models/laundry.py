"""Laundry models - master data (DB-10, part 1)."""
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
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
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class LinenCondition(Base):
    __tablename__ = "linen_condition"
    __table_args__ = (
        CheckConstraint("(code = 'discarded') = is_terminal", name="ck_linen_condition_terminal"),
        {"schema": "laundry"},
    )

    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    is_terminal: Mapped[bool] = mapped_column()
    sort_order: Mapped[int] = mapped_column(Integer)


class LinenConditionTransition(Base):
    __tablename__ = "linen_condition_transition"
    __table_args__ = (
        UniqueConstraint("from_code", "to_code", name="uq_linen_condition_transition"),
        CheckConstraint("from_code <> to_code", name="ck_linen_transition_not_self"),
        Index("ix_linen_transition_from", "from_code", "to_code"),
        {"schema": "laundry"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    from_code: Mapped[str] = mapped_column(String(30), ForeignKey("laundry.linen_condition.code"))
    to_code: Mapped[str] = mapped_column(String(30), ForeignKey("laundry.linen_condition.code"))
    is_allowed: Mapped[bool] = mapped_column(server_default=text("true"))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class LinenType(Base):
    __tablename__ = "linen_type"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_linen_type_code"),
        UniqueConstraint("tenant_id", "id", name="uq_linen_type_tenant_id"),
        Index("ix_linen_type_item", "tenant_id", "inventory_item_id"),
        Index("ix_linen_type_code", "tenant_id", "code"),
        {"schema": "laundry"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    inventory_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    size: Mapped[str | None] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LinenBatch(Base):
    __tablename__ = "linen_batch"
    __table_args__ = (
        UniqueConstraint("tenant_id", "linen_type_id", "batch_number", name="uq_linen_batch_number"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_linen_batch_scope_id"),
        CheckConstraint("quantity >= 0", name="ck_linen_batch_quantity"),
        Index("ix_linen_batch_type", "tenant_id", "linen_type_id"),
        Index("ix_linen_batch_condition", "tenant_id", "condition_code"),
        Index("ix_linen_batch_property", "tenant_id", "property_id"),
        {"schema": "laundry"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    linen_type_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    inventory_batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    batch_number: Mapped[str] = mapped_column(String(80))
    condition_code: Mapped[str] = mapped_column(String(30), ForeignKey("laundry.linen_condition.code"))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Provider(Base):
    """Native laundry service provider (R-22), optionally linked to a procurement supplier."""

    __tablename__ = "provider"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_provider_code"),
        UniqueConstraint("tenant_id", "id", name="uq_provider_tenant_id"),
        CheckConstraint("turnaround_days IS NULL OR turnaround_days >= 0", name="ck_provider_turnaround"),
        CheckConstraint("status IN ('active','inactive','blocked')", name="ck_provider_status"),
        Index("ix_provider_supplier", "tenant_id", "supplier_id"),
        Index("ix_provider_code", "tenant_id", "code"),
        {"schema": "laundry"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(200))
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    contact: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    turnaround_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProviderPrice(Base):
    __tablename__ = "provider_price"
    __table_args__ = (
        UniqueConstraint("tenant_id", "provider_id", "linen_type_id", "effective_from", name="uq_provider_price"),
        CheckConstraint("unit_price >= 0", name="ck_provider_price_amount"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_provider_price_dates"),
        CheckConstraint("status IN ('active','inactive')", name="ck_provider_price_status"),
        Index("ix_provider_price_provider", "tenant_id", "provider_id"),
        Index("ix_provider_price_effective", "tenant_id", "effective_from", "effective_to"),
        {"schema": "laundry"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    provider_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    linen_type_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Job(Base):
    __tablename__ = "job"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "job_number", name="uq_laundry_job_number"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_laundry_job_scope_id"),
        CheckConstraint(
            "(service_mode = 'outsourced' AND provider_id IS NOT NULL) OR (service_mode = 'internal' AND provider_id IS NULL)",
            name="ck_job_provider",
        ),
        CheckConstraint("dispatch_at IS NULL OR collected_at IS NULL OR dispatch_at >= collected_at", name="ck_job_dispatch"),
        CheckConstraint("received_at IS NULL OR dispatch_at IS NULL OR received_at >= dispatch_at", name="ck_job_receive"),
        CheckConstraint("total_cost >= 0", name="ck_job_cost"),
        Index("ix_laundry_job_property", "tenant_id", "property_id"),
        Index("ix_laundry_job_provider", "tenant_id", "provider_id"),
        Index("ix_laundry_job_status", "tenant_id", "status", "created_at"),
        {"schema": "laundry"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    provider_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    supplier_invoice_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    job_number: Mapped[str] = mapped_column(String(40))
    service_mode: Mapped[str] = mapped_column(String(20))
    job_type: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    dispatch_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    total_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class JobLine(Base):
    __tablename__ = "job_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_laundry_job_line_scope_id"),
        CheckConstraint("quantity > 0 AND unit_cost >= 0 AND total_cost >= 0", name="ck_job_line_amounts"),
        Index("ix_laundry_job_line_job", "tenant_id", "job_id"),
        Index("ix_laundry_job_line_type", "tenant_id", "linen_type_id"),
        Index("ix_laundry_job_line_batch", "tenant_id", "linen_batch_id"),
        {"schema": "laundry"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    linen_type_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    linen_batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    condition_code: Mapped[str] = mapped_column(String(30), ForeignKey("laundry.linen_condition.code"))
    stock_movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    total_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class JobEvent(Base):
    __tablename__ = "job_event"
    __table_args__ = (
        Index("ix_laundry_job_event_job", "tenant_id", "job_id", "occurred_at"),
        {"schema": "laundry"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    event_type: Mapped[str] = mapped_column(String(40))
    details: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    recorded_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LinenConditionLog(Base):
    __tablename__ = "linen_condition_log"
    __table_args__ = (
        CheckConstraint("from_code <> to_code", name="ck_linen_condition_log_change"),
        Index("ix_linen_condition_log_batch", "tenant_id", "linen_batch_id", "changed_at"),
        Index("ix_linen_condition_log_line", "tenant_id", "job_line_id"),
        {"schema": "laundry"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    linen_batch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    job_line_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    from_code: Mapped[str] = mapped_column(String(30), ForeignKey("laundry.linen_condition.code"))
    to_code: Mapped[str] = mapped_column(String(30), ForeignKey("laundry.linen_condition.code"))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    reason: Mapped[str | None] = mapped_column(String(120), nullable=True)
    changed_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LinenException(Base):
    __tablename__ = "linen_exception"
    __table_args__ = (
        Index("ix_linen_exception_property", "tenant_id", "property_id", "occurred_at"),
        Index("ix_linen_exception_status", "tenant_id", "status"),
        {"schema": "laundry"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    linen_batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    job_line_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    replacement_linen_type_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    stock_movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    finance_journal_line_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    exception_type: Mapped[str] = mapped_column(String(40))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    cost_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'open'"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
