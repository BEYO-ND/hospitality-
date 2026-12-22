"""PMS models - reservation lifecycle (DB-04, part 2)."""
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
from app.models.versioning import VersionedMixin


class ReservationStatus(Base):
    """Global lookup (R-13). No tenant column."""

    __tablename__ = "reservation_status"
    __table_args__ = (
        CheckConstraint(
            "(code IN ('confirmed','checked_in')) = blocks_availability", name="ck_reservation_status_flags"
        ),
        {"schema": "pms"},
    )

    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    blocks_availability: Mapped[bool] = mapped_column()
    is_terminal: Mapped[bool] = mapped_column()
    sort_order: Mapped[int] = mapped_column(Integer)


class ReservationStatusTransition(Base):
    __tablename__ = "reservation_status_transition"
    __table_args__ = (
        UniqueConstraint("from_code", "to_code", name="uq_status_transition"),
        CheckConstraint("from_code <> to_code", name="ck_status_transition_not_self"),
        Index("ix_status_transition_from", "from_code", "to_code"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    from_code: Mapped[str] = mapped_column(String(30), ForeignKey("pms.reservation_status.code"))
    to_code: Mapped[str] = mapped_column(String(30), ForeignKey("pms.reservation_status.code"))
    is_allowed: Mapped[bool] = mapped_column(server_default=text("true"))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class AvailabilityBlock(Base):
    __tablename__ = "availability_block"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "accommodation_unit_id", "start_date", "end_date", "reason", name="uq_availability_block"
        ),
        CheckConstraint("end_date > start_date", name="ck_availability_block_dates"),
        CheckConstraint("status IN ('active','released')", name="ck_availability_block_status"),
        Index("ix_availability_block_unit_dates", "tenant_id", "accommodation_unit_id", "start_date", "end_date"),
        Index("ix_availability_block_property_dates", "tenant_id", "property_id", "start_date", "end_date"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accommodation_unit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    reason: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Reservation(VersionedMixin, Base):
    __tablename__ = "reservation"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_reservation_code"),
        UniqueConstraint("tenant_id", "id", name="uq_reservation_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_reservation_scope_id"),
        CheckConstraint("check_out_date > check_in_date", name="ck_reservation_dates"),
        CheckConstraint("adults >= 1 AND children >= 0", name="ck_reservation_guests"),
        CheckConstraint(
            "base_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0",
            name="ck_reservation_amounts",
        ),
        CheckConstraint("status_code <> 'tentative' OR tentative_expires_at IS NOT NULL", name="ck_reservation_tentative_expiry"),
        CheckConstraint(
            "status_code NOT IN ('confirmed','checked_in','checked_out') OR accommodation_unit_id IS NOT NULL",
            name="ck_reservation_assignment",
        ),
        Index("ix_reservation_property", "tenant_id", "property_id", "check_in_date"),
        Index("ix_reservation_guest", "tenant_id", "guest_profile_id"),
        Index("ix_reservation_status", "tenant_id", "status_code", "check_in_date"),
        Index("ix_reservation_tenant_unit_start", "tenant_id", "accommodation_unit_id", "check_in_date", "check_out_date"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    guest_profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accommodation_category_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accommodation_unit_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    rate_plan_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status_code: Mapped[str] = mapped_column(String(30), ForeignKey("pms.reservation_status.code"))
    check_in_date: Mapped[date] = mapped_column(Date)
    check_out_date: Mapped[date] = mapped_column(Date)
    adults: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    children: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    source: Mapped[str] = mapped_column(String(30), server_default=text("'direct'"))
    tentative_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    checked_out_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancel_reason: Mapped[str | None] = mapped_column(String(120), nullable=True)
    base_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(12, 6), server_default=text("0"))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    tax_code_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ReservationNightlyRate(Base):
    __tablename__ = "reservation_nightly_rate"
    __table_args__ = (
        UniqueConstraint("tenant_id", "reservation_id", "stay_date", name="uq_reservation_nightly_rate"),
        CheckConstraint(
            "base_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0",
            name="ck_nightly_rate_amounts",
        ),
        Index("ix_nightly_rate_reservation", "tenant_id", "reservation_id", "stay_date"),
        Index("ix_nightly_rate_date", "tenant_id", "property_id", "stay_date"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    reservation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    stay_date: Mapped[date] = mapped_column(Date)
    base_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(12, 6), server_default=text("0"))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    tax_code_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class ReservationChange(Base):
    __tablename__ = "reservation_change"
    __table_args__ = (
        CheckConstraint(
            "change_type IN ('created','status_changed','dates_changed','unit_changed','rate_changed','cancelled','guest_changed')",
            name="ck_reservation_change_type",
        ),
        Index("ix_reservation_change_reservation", "tenant_id", "reservation_id", "changed_at"),
        Index("ix_reservation_change_property", "tenant_id", "property_id", "change_type", "changed_at"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    reservation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    change_type: Mapped[str] = mapped_column(String(40))
    from_values: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    to_values: Mapped[dict] = mapped_column(JSONB)
    old_status_code: Mapped[str | None] = mapped_column(String(30), ForeignKey("pms.reservation_status.code"), nullable=True)
    new_status_code: Mapped[str | None] = mapped_column(String(30), ForeignKey("pms.reservation_status.code"), nullable=True)
    reason: Mapped[str | None] = mapped_column(String(160), nullable=True)
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    changed_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
