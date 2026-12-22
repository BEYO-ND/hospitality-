"""Point of Sale models: terminals, shifts, sales, payments, refunds and receipts."""
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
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


class PosTerminal(Base):
    """A till/tablet. Sales and shifts belong to one terminal."""

    __tablename__ = "terminal"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_pos_terminal_code"),
        UniqueConstraint("tenant_id", "device_key", name="uq_pos_terminal_device"),
        UniqueConstraint("tenant_id", "id", name="uq_pos_terminal_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_pos_terminal_scope_id"),
        CheckConstraint("status IN ('active','inactive','maintenance')", name="ck_pos_terminal_status"),
        Index("ix_pos_terminal_property", "tenant_id", "property_id"),
        Index("ix_pos_terminal_outlet", "tenant_id", "outlet_id"),
        ForeignKeyConstraint(
            ["tenant_id", "property_id", "inventory_warehouse_id"],
            ["inventory.warehouse.tenant_id", "inventory.warehouse.property_id", "inventory.warehouse.id"],
            name="fk_pos_terminal_warehouse",
        ),
        {"schema": "pos"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    outlet_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    location_note: Mapped[str | None] = mapped_column(String(160), nullable=True)
    device_key: Mapped[str | None] = mapped_column(String(120), nullable=True)
    # Stock for sold menu items is issued from this warehouse.
    inventory_warehouse_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PosShift(Base):
    """Cash drawer session. At most one open shift per terminal."""

    __tablename__ = "shift"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_pos_shift_tenant_id"),
        CheckConstraint("status IN ('open','closed')", name="ck_pos_shift_status"),
        CheckConstraint(
            "opening_float >= 0 AND expected_cash >= 0 AND (counted_cash IS NULL OR counted_cash >= 0)",
            name="ck_pos_shift_amounts",
        ),
        CheckConstraint(
            "status <> 'closed' OR (closed_at IS NOT NULL AND counted_cash IS NOT NULL)",
            name="ck_pos_shift_closed",
        ),
        Index("ix_pos_shift_terminal", "tenant_id", "terminal_id", "opened_at"),
        ForeignKeyConstraint(["tenant_id", "terminal_id"], ["pos.terminal.tenant_id", "pos.terminal.id"], name="fk_pos_shift_terminal"),
        {"schema": "pos"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    terminal_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'open'"))
    opened_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    closed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    opening_float: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    expected_cash: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    counted_cash: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    cash_variance: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PosSale(Base):
    """A ticket: held, completed, voided or refunded."""

    __tablename__ = "sale"
    __table_args__ = (
        UniqueConstraint("tenant_id", "sale_number", name="uq_pos_sale_number"),
        UniqueConstraint("tenant_id", "id", name="uq_pos_sale_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_pos_sale_scope_id"),
        CheckConstraint("status IN ('held','completed','voided','refunded')", name="ck_pos_sale_status"),
        CheckConstraint(
            "subtotal_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 "
            "AND service_charge_amount >= 0 AND tip_amount >= 0 AND total_amount >= 0",
            name="ck_pos_sale_amounts",
        ),
        CheckConstraint("status <> 'completed' OR completed_at IS NOT NULL", name="ck_pos_sale_completed"),
        CheckConstraint("status <> 'held' OR held_at IS NOT NULL", name="ck_pos_sale_held"),
        CheckConstraint("tip_distribution IN ('pooled','individual')", name="ck_pos_sale_tip_distribution"),
        CheckConstraint("service_charge_distribution IN ('house','staff')", name="ck_pos_sale_service_distribution"),
        Index("ix_pos_sale_terminal", "tenant_id", "terminal_id", "created_at"),
        Index("ix_pos_sale_shift", "tenant_id", "shift_id"),
        Index("ix_pos_sale_status", "tenant_id", "status"),
        Index("ix_pos_sale_folio", "tenant_id", "guest_folio_id"),
        ForeignKeyConstraint(["tenant_id", "terminal_id"], ["pos.terminal.tenant_id", "pos.terminal.id"], name="fk_pos_sale_terminal"),
        ForeignKeyConstraint(["tenant_id", "shift_id"], ["pos.shift.tenant_id", "pos.shift.id"], name="fk_pos_sale_shift"),
        ForeignKeyConstraint(
            ["tenant_id", "property_id", "guest_folio_id"],
            ["guests.folio.tenant_id", "guests.folio.property_id", "guests.folio.id"],
            name="fk_pos_sale_folio",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "reservation_id"],
            ["pms.reservation.tenant_id", "pms.reservation.id"],
            name="fk_pos_sale_reservation",
        ),
        {"schema": "pos"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    terminal_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    shift_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    sale_number: Mapped[str] = mapped_column(String(40))
    sale_type: Mapped[str] = mapped_column(String(30), server_default=text("'walk_in'"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'held'"))
    currency_code: Mapped[str] = mapped_column(String(3), server_default=text("'EUR'"))
    guest_folio_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reservation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    subtotal_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    # True: line prices already contain tax; False: tax is added on top.
    tax_inclusive: Mapped[bool] = mapped_column(server_default=text("false"))
    service_charge_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    tip_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    tip_distribution: Mapped[str] = mapped_column(String(30), server_default=text("'pooled'"))
    service_charge_distribution: Mapped[str] = mapped_column(String(30), server_default=text("'house'"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    held_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PosSaleLine(Base):
    """One item on a sale. Idempotent per sale by client key."""

    __tablename__ = "sale_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "sale_id", "line_no", name="uq_pos_sale_line_no"),
        UniqueConstraint("tenant_id", "sale_id", "idempotency_key", name="uq_pos_sale_line_idempotency"),
        UniqueConstraint("tenant_id", "id", name="uq_pos_sale_line_tenant_id"),
        CheckConstraint(
            "quantity > 0 AND unit_price >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND line_total >= 0",
            name="ck_pos_sale_line_amounts",
        ),
        CheckConstraint("status IN ('active','voided')", name="ck_pos_sale_line_status"),
        Index("ix_pos_sale_line_sale", "tenant_id", "sale_id", "line_no"),
        ForeignKeyConstraint(["tenant_id", "sale_id"], ["pos.sale.tenant_id", "pos.sale.id"], name="fk_pos_sale_line_sale"),
        ForeignKeyConstraint(
            ["tenant_id", "menu_item_id"],
            ["restaurant.menu_item.tenant_id", "restaurant.menu_item.id"],
            name="fk_pos_sale_line_menu_item",
        ),
        {"schema": "pos"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    sale_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    line_no: Mapped[int] = mapped_column(Integer)
    idempotency_key: Mapped[str] = mapped_column(String(120))
    menu_item_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    inventory_item_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    description: Mapped[str] = mapped_column(String(255))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    line_total: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PosPayment(Base):
    """Money taken for a sale (split payments allowed)."""

    __tablename__ = "payment"
    __table_args__ = (
        UniqueConstraint("tenant_id", "sale_id", "payment_seq", name="uq_pos_payment_seq"),
        UniqueConstraint("tenant_id", "sale_id", "idempotency_key", name="uq_pos_payment_idempotency"),
        UniqueConstraint("tenant_id", "id", name="uq_pos_payment_tenant_id"),
        CheckConstraint("amount > 0", name="ck_pos_payment_amount"),
        CheckConstraint("method IN ('cash','card','room_charge','wallet','other')", name="ck_pos_payment_method"),
        CheckConstraint("status IN ('pending','captured','voided','refunded')", name="ck_pos_payment_status"),
        Index("ix_pos_payment_sale", "tenant_id", "sale_id"),
        ForeignKeyConstraint(["tenant_id", "sale_id"], ["pos.sale.tenant_id", "pos.sale.id"], name="fk_pos_payment_sale"),
        {"schema": "pos"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    sale_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    payment_seq: Mapped[int] = mapped_column(Integer)
    method: Mapped[str] = mapped_column(String(30))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'captured'"))
    idempotency_key: Mapped[str] = mapped_column(String(120))
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PosRefund(Base):
    """A refund request against a sale or one of its payments."""

    __tablename__ = "refund"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_pos_refund_tenant_id"),
        CheckConstraint("amount > 0", name="ck_pos_refund_amount"),
        CheckConstraint("status IN ('pending','approved','rejected','processed')", name="ck_pos_refund_status"),
        CheckConstraint("status <> 'processed' OR processed_at IS NOT NULL", name="ck_pos_refund_processed"),
        Index("ix_pos_refund_sale", "tenant_id", "sale_id"),
        ForeignKeyConstraint(["tenant_id", "sale_id"], ["pos.sale.tenant_id", "pos.sale.id"], name="fk_pos_refund_sale"),
        ForeignKeyConstraint(
            ["tenant_id", "payment_id"], ["pos.payment.tenant_id", "pos.payment.id"], name="fk_pos_refund_payment"
        ),
        ForeignKeyConstraint(
            ["tenant_id", "receipt_id"], ["pos.receipt.tenant_id", "pos.receipt.id"], name="fk_pos_refund_receipt"
        ),
        {"schema": "pos"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    sale_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    payment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    receipt_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reason: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PosReceipt(Base):
    """The printable receipt for a completed sale (one per sale)."""

    __tablename__ = "receipt"
    __table_args__ = (
        UniqueConstraint("tenant_id", "sale_id", name="uq_pos_receipt_sale"),
        UniqueConstraint("tenant_id", "receipt_number", name="uq_pos_receipt_number"),
        UniqueConstraint("tenant_id", "id", name="uq_pos_receipt_tenant_id"),
        CheckConstraint("printed_count >= 0", name="ck_pos_receipt_printed"),
        ForeignKeyConstraint(["tenant_id", "sale_id"], ["pos.sale.tenant_id", "pos.sale.id"], name="fk_pos_receipt_sale"),
        {"schema": "pos"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    sale_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    receipt_number: Mapped[str] = mapped_column(String(40))
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    printed_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    document_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class HeldSale(Base):
    """Parking metadata for a sale left on hold and resumed later."""

    __tablename__ = "held_sale"
    __table_args__ = (
        UniqueConstraint("tenant_id", "sale_id", name="uq_pos_held_sale"),
        UniqueConstraint("tenant_id", "terminal_id", "label", name="uq_pos_held_sale_label"),
        CheckConstraint("expires_at IS NULL OR expires_at > held_at", name="ck_pos_held_sale_expiry"),
        Index("ix_pos_held_sale_terminal", "tenant_id", "terminal_id", "held_at"),
        ForeignKeyConstraint(["tenant_id", "sale_id"], ["pos.sale.tenant_id", "pos.sale.id"], name="fk_pos_held_sale_sale"),
        ForeignKeyConstraint(
            ["tenant_id", "terminal_id"], ["pos.terminal.tenant_id", "pos.terminal.id"], name="fk_pos_held_sale_terminal"
        ),
        {"schema": "pos"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    sale_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    terminal_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    label: Mapped[str] = mapped_column(String(80))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    held_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    held_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    resumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PosCashMovement(Base):
    """Cash paid in/out of the drawer during a shift (float top-ups, drops, payouts)."""

    __tablename__ = "cash_movement"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_pos_cash_movement_tenant_id"),
        CheckConstraint("movement_type IN ('in','out','drop','payout')", name="ck_pos_cash_movement_type"),
        CheckConstraint("amount > 0", name="ck_pos_cash_movement_amount"),
        Index("ix_pos_cash_movement_shift", "tenant_id", "shift_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    shift_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    movement_type: Mapped[str] = mapped_column(String(20))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    reason: Mapped[str] = mapped_column(String(255))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        *__table_args__,
        ForeignKeyConstraint(["tenant_id", "shift_id"], ["pos.shift.tenant_id", "pos.shift.id"], name="fk_pos_cash_movement_shift"),
        {"schema": "pos"},
    )


class PosRefundLine(Base):
    """One line of a refund: how many units of a sale line came back."""

    __tablename__ = "refund_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "refund_id", "sale_line_id", name="uq_pos_refund_line"),
        CheckConstraint("quantity > 0 AND amount >= 0", name="ck_pos_refund_line_amounts"),
        Index("ix_pos_refund_line_refund", "tenant_id", "refund_id"),
        Index("ix_pos_refund_line_sale_line", "tenant_id", "sale_line_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    refund_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    sale_line_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        *__table_args__,
        ForeignKeyConstraint(["tenant_id", "refund_id"], ["pos.refund.tenant_id", "pos.refund.id"], name="fk_pos_refund_line_refund"),
        ForeignKeyConstraint(
            ["tenant_id", "sale_line_id"], ["pos.sale_line.tenant_id", "pos.sale_line.id"], name="fk_pos_refund_line_sale_line"
        ),
        {"schema": "pos"},
    )
