"""Guest profiles and folios (DB-05)."""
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
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class GuestProfile(Base):
    __tablename__ = "guest_profile"
    __table_args__ = (
        UniqueConstraint("tenant_id", "user_id", name="uq_guest_profile_user"),
        UniqueConstraint("tenant_id", "id", name="uq_guest_profile_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_guest_status"),
        Index("ix_guest_profile_tenant", "tenant_id", "status"),
        Index("ix_guest_profile_email", "tenant_id", "email"),
        Index("ix_guest_profile_phone", "tenant_id", "phone"),
        Index("ix_guest_profile_user", "tenant_id", "user_id"),
        {"schema": "guests"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    guest_type: Mapped[str] = mapped_column(String(20))
    first_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    company_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    id_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    id_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    address: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    preferences: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ReservationGuest(Base):
    __tablename__ = "reservation_guest"
    __table_args__ = (
        UniqueConstraint("tenant_id", "reservation_id", "guest_profile_id", name="uq_reservation_guest"),
        Index("ix_reservation_guest_reservation", "tenant_id", "reservation_id"),
        Index("ix_reservation_guest_profile", "tenant_id", "guest_profile_id"),
        {"schema": "guests"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    reservation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    guest_profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    guest_role: Mapped[str] = mapped_column(String(20))
    is_folio_authorized: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Folio(Base):
    __tablename__ = "folio"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "code", name="uq_folio_code"),
        UniqueConstraint("tenant_id", "id", name="uq_folio_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_folio_scope_id"),
        Index("ix_folio_property", "tenant_id", "property_id", "opened_at"),
        Index("ix_folio_guest", "tenant_id", "guest_profile_id"),
        Index("ix_folio_reservation", "tenant_id", "reservation_id"),
        Index("ix_folio_status", "tenant_id", "status"),
        {"schema": "guests"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    guest_profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    reservation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accounting_book_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    source_type: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'open'"))
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finance_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FolioAuthorization(Base):
    __tablename__ = "folio_authorization"
    __table_args__ = (
        UniqueConstraint("tenant_id", "folio_id", "guest_profile_id", "module_code", name="uq_folio_authorization"),
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="ck_authorization_dates"),
        CheckConstraint("max_amount IS NULL OR max_amount >= 0", name="ck_authorization_amount"),
        CheckConstraint("status IN ('active','revoked','expired')", name="ck_authorization_status"),
        Index("ix_authorization_folio", "tenant_id", "folio_id"),
        Index("ix_authorization_guest", "tenant_id", "guest_profile_id", "status"),
        Index("ix_authorization_module", "tenant_id", "module_code", "status"),
        {"schema": "guests"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    folio_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    guest_profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    module_code: Mapped[str] = mapped_column(String(40))
    max_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    valid_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    granted_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FolioLine(Base):
    __tablename__ = "folio_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "folio_id", "idempotency_key", name="uq_folio_line_idempotency"),
        UniqueConstraint("tenant_id", "id", name="uq_folio_line_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_folio_line_scope_id"),
        CheckConstraint("quantity > 0 AND unit_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0", name="ck_folio_line_amounts"),
        CheckConstraint("reversal_of_line_id <> id", name="ck_folio_line_no_self_reversal"),
        CheckConstraint("status IN ('active','voided')", name="ck_folio_line_status"),
        Index("ix_folio_line_folio", "tenant_id", "folio_id", "created_at"),
        Index("ix_folio_line_source", "tenant_id", "source_module", "source_id"),
        Index("ix_folio_line_tax_code", "tenant_id", "tax_code_id"),
        {"schema": "guests"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    folio_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    idempotency_key: Mapped[str] = mapped_column(String(120))
    line_type: Mapped[str] = mapped_column(String(30))
    source_module: Mapped[str] = mapped_column(String(40))
    source_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    source_event_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    description: Mapped[str] = mapped_column(String(255))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("1"))
    unit_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(12, 6), server_default=text("0"))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    tax_code_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    reversal_of_line_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    finance_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FolioLineTax(Base):
    __tablename__ = "folio_line_tax"
    __table_args__ = (
        UniqueConstraint("tenant_id", "folio_line_id", "tax_code_id", "calculation_order", name="uq_folio_line_tax"),
        CheckConstraint("tax_amount >= 0 AND tax_rate >= 0", name="ck_folio_line_tax_amount"),
        Index("ix_folio_line_tax_line", "tenant_id", "folio_line_id", "calculation_order"),
        Index("ix_folio_line_tax_tax_code", "tenant_id", "tax_code_id"),
        {"schema": "guests"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    folio_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    folio_line_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    tax_code_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    calculation_order: Mapped[int] = mapped_column(Integer)
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(12, 6))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Deposit(Base):
    __tablename__ = "deposit"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_deposit_tenant_id"),
        CheckConstraint("amount > 0", name="ck_deposit_amount"),
        CheckConstraint("applied_at IS NULL OR applied_at >= received_at", name="ck_deposit_dates"),
        CheckConstraint("status <> 'refunded' OR refunded_at IS NOT NULL", name="ck_deposit_refund"),
        CheckConstraint("status IN ('held','applied','refunded','cancelled')", name="ck_deposit_status"),
        Index("ix_deposit_property", "tenant_id", "property_id", "received_at"),
        Index("ix_deposit_reservation", "tenant_id", "reservation_id"),
        Index("ix_deposit_folio", "tenant_id", "folio_id"),
        Index("ix_deposit_guest", "tenant_id", "guest_profile_id"),
        {"schema": "guests"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    guest_profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    reservation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    folio_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    deposit_policy_code: Mapped[str] = mapped_column(String(40))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    method: Mapped[str] = mapped_column(String(30))
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'held'"))
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finance_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FolioPayment(Base):
    __tablename__ = "folio_payment"
    __table_args__ = (
        UniqueConstraint("tenant_id", "folio_id", "idempotency_key", name="uq_folio_payment_idempotency"),
        UniqueConstraint("tenant_id", "id", name="uq_folio_payment_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_folio_payment_scope_id"),
        CheckConstraint("amount > 0", name="ck_folio_payment_amount"),
        CheckConstraint("status IN ('captured','voided','refunded')", name="ck_folio_payment_status"),
        Index("ix_folio_payment_folio", "tenant_id", "folio_id", "paid_at"),
        Index("ix_folio_payment_deposit", "tenant_id", "deposit_id"),
        Index("ix_folio_payment_status", "tenant_id", "status"),
        {"schema": "guests"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    folio_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    deposit_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(120))
    method: Mapped[str] = mapped_column(String(30))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'captured'"))
    finance_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PaymentAllocation(Base):
    __tablename__ = "payment_allocation"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payment_allocation_amount"),
        Index("ix_allocation_payment", "tenant_id", "payment_id"),
        Index("ix_allocation_line", "tenant_id", "folio_line_id"),
        Index("ix_allocation_property", "tenant_id", "property_id", "allocated_at"),
        {"schema": "guests"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    payment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    folio_line_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    allocated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Refund(Base):
    __tablename__ = "refund"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_refund_amount"),
        CheckConstraint("payment_id IS NOT NULL OR deposit_id IS NOT NULL", name="ck_refund_target"),
        CheckConstraint("status IN ('pending','approved','processed','rejected','cancelled')", name="ck_refund_status"),
        Index("ix_refund_folio", "tenant_id", "folio_id", "created_at"),
        Index("ix_refund_status", "tenant_id", "status"),
        Index("ix_refund_deposit", "tenant_id", "deposit_id"),
        Index("ix_refund_payment", "tenant_id", "payment_id"),
        {"schema": "guests"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    folio_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    payment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    deposit_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    approval_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    reason: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    requested_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finance_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
