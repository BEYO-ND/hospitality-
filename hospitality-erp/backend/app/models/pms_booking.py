"""External website booking requests (separate from PMS reservation lifecycle)."""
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


class BookingRequest(Base):
    __tablename__ = "booking_request"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_booking_request_tenant_id"),
        UniqueConstraint("website_connection_id", "idempotency_key", name="uq_booking_request_connection_idempotency"),
        CheckConstraint("check_out_date > check_in_date", name="ck_booking_request_dates"),
        CheckConstraint("adults >= 1 AND children >= 0", name="ck_booking_request_guests"),
        CheckConstraint(
            "subtotal_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0 AND deposit_amount >= 0",
            name="ck_booking_request_amounts",
        ),
        CheckConstraint(
            "request_status IN ('received','under_review','additional_information_required','alternative_proposed','awaiting_guest_acceptance','awaiting_deposit','confirmed','declined','cancelled','expired')",
            name="ck_booking_request_status",
        ),
        CheckConstraint(
            "payment_status IN ('not_required','deposit_requested','pending','paid','partially_paid','failed','refunded','reconciliation_required')",
            name="ck_booking_request_payment_status",
        ),
        CheckConstraint("booking_mode IN ('request_to_book','instant_confirmation','deposit_confirmation')", name="ck_booking_request_mode"),
        Index("ix_booking_request_property", "tenant_id", "property_id", "created_at"),
        Index("ix_booking_request_status", "tenant_id", "request_status", "created_at"),
        Index("ix_booking_request_connection", "tenant_id", "website_connection_id", "created_at"),
        Index("ix_booking_request_reservation", "tenant_id", "reservation_id"),
        Index("ix_booking_request_dates", "tenant_id", "property_id", "check_in_date", "check_out_date"),
        Index("ix_booking_request_hold", "tenant_id", "request_status", "hold_expires_at"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    website_connection_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    reservation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    guest_profile_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    accommodation_category_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    accommodation_unit_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    request_status: Mapped[str] = mapped_column(String(40), server_default=text("'received'"))
    payment_status: Mapped[str] = mapped_column(String(30), server_default=text("'not_required'"))
    source: Mapped[str] = mapped_column(String(40), server_default=text("'website'"))
    booking_mode: Mapped[str] = mapped_column(String(30))
    guest_first_name: Mapped[str] = mapped_column(String(120))
    guest_last_name: Mapped[str] = mapped_column(String(120))
    guest_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    guest_phone: Mapped[str | None] = mapped_column(String(60), nullable=True)
    guest_country: Mapped[str | None] = mapped_column(String(80), nullable=True)
    check_in_date: Mapped[date] = mapped_column(Date)
    check_out_date: Mapped[date] = mapped_column(Date)
    adults: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    children: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    currency_code: Mapped[str] = mapped_column(String(3), server_default=text("'LKR'"))
    nightly_rates: Mapped[list] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    subtotal_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    deposit_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    pricing_snapshot: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    special_requests: Mapped[str | None] = mapped_column(Text, nullable=True)
    management_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    decline_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(120), nullable=True)
    hold_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    guest_response_token_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    alternative_check_in_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    alternative_check_out_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    alternative_total_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    assigned_to_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BookingRequestEvent(Base):
    __tablename__ = "booking_request_event"
    __table_args__ = (
        Index("ix_booking_request_event_request", "tenant_id", "booking_request_id", "created_at"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    booking_request_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    event_type: Mapped[str] = mapped_column(String(60))
    from_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    to_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    actor_type: Mapped[str] = mapped_column(String(20))
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
