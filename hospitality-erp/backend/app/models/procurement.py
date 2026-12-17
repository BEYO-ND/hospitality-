"""Procurement models - suppliers and purchase requests (DB-09, part 1)."""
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


class Supplier(Base):
    __tablename__ = "supplier"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_supplier_code"),
        UniqueConstraint("tenant_id", "id", name="uq_supplier_tenant_id"),
        CheckConstraint("supplier_type IN ('goods','services','both')", name="ck_supplier_type"),
        CheckConstraint("status IN ('active','inactive','blocked')", name="ck_supplier_status"),
        CheckConstraint("payment_term_days >= 0", name="ck_payment_term_days"),
        Index("ix_supplier_code", "tenant_id", "code"),
        Index("ix_supplier_status", "tenant_id", "status"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(200))
    legal_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    supplier_type: Mapped[str] = mapped_column(String(30))
    tax_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    payment_term_days: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    address: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SupplierContact(Base):
    __tablename__ = "supplier_contact"
    __table_args__ = (
        CheckConstraint("email IS NOT NULL OR phone IS NOT NULL", name="ck_contact_channel"),
        Index("ix_supplier_contact_supplier", "tenant_id", "supplier_id"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    contact_name: Mapped[str] = mapped_column(String(160))
    role: Mapped[str | None] = mapped_column(String(80), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PurchaseRequest(Base):
    __tablename__ = "purchase_request"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "request_number", name="uq_purchase_request_number"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_purchase_request_scope_id"),
        CheckConstraint(
            "status IN ('draft','submitted','approved','rejected','ordered','cancelled')", name="ck_purchase_request_status"
        ),
        Index("ix_purchase_request_property", "tenant_id", "property_id"),
        Index("ix_purchase_request_department", "tenant_id", "department_id"),
        Index("ix_purchase_request_status", "tenant_id", "status"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("property.property.id"))
    department_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    request_number: Mapped[str] = mapped_column(String(40))
    requested_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    needed_by: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(30), server_default=text("'draft'"))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PurchaseRequestLine(Base):
    __tablename__ = "purchase_request_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "purchase_request_id", "line_no", name="uq_request_line"),
        CheckConstraint("quantity > 0 AND estimated_unit_cost >= 0", name="ck_request_line_amounts"),
        CheckConstraint("inventory_item_id IS NULL OR uom_id IS NOT NULL", name="ck_request_goods_line"),
        Index("ix_request_line_request", "tenant_id", "purchase_request_id"),
        Index("ix_request_line_item", "tenant_id", "inventory_item_id"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    purchase_request_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    line_no: Mapped[int] = mapped_column(Integer)
    inventory_item_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    description: Mapped[str] = mapped_column(String(255))
    uom_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    estimated_unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    tax_code_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    needed_by: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PurchaseApproval(Base):
    __tablename__ = "purchase_approval"
    __table_args__ = (
        CheckConstraint(
            "(purchase_request_id IS NOT NULL AND purchase_order_id IS NULL) "
            "OR (purchase_request_id IS NULL AND purchase_order_id IS NOT NULL)",
            name="ck_approval_target",
        ),
        CheckConstraint("decision <> 'pending' OR decided_at IS NULL", name="ck_approval_decision"),
        Index("ix_approval_request", "tenant_id", "purchase_request_id"),
        Index("ix_approval_order", "tenant_id", "purchase_order_id"),
        Index("ix_approval_approver", "tenant_id", "approver_id"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    purchase_request_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    purchase_order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    approver_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    step_no: Mapped[int] = mapped_column(Integer)
    decision: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PurchaseOrder(Base):
    __tablename__ = "purchase_order"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "order_number", name="uq_purchase_order_number"),
        UniqueConstraint("tenant_id", "id", name="uq_purchase_order_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_purchase_order_scope_id"),
        CheckConstraint(
            "status IN ('draft','pending_approval','approved','issued','partially_received','received','closed','cancelled')",
            name="ck_purchase_order_status",
        ),
        Index("ix_purchase_order_property", "tenant_id", "property_id"),
        Index("ix_purchase_order_supplier", "tenant_id", "supplier_id"),
        Index("ix_purchase_order_request", "tenant_id", "purchase_request_id"),
        Index("ix_purchase_order_status", "tenant_id", "status"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    purchase_request_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    amends_purchase_order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    order_number: Mapped[str] = mapped_column(String(40))
    order_date: Mapped[date] = mapped_column(Date)
    expected_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(30), server_default=text("'draft'"))
    issued_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PurchaseOrderLine(Base):
    __tablename__ = "purchase_order_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "purchase_order_id", "line_no", name="uq_purchase_order_line"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_purchase_order_line_scope_id"),
        CheckConstraint(
            "ordered_quantity > 0 AND received_quantity >= 0 AND returned_quantity >= 0 AND received_quantity <= ordered_quantity",
            name="ck_po_line_quantities",
        ),
        CheckConstraint("unit_cost >= 0", name="ck_po_line_cost"),
        Index("ix_po_line_order", "tenant_id", "purchase_order_id"),
        Index("ix_po_line_item", "tenant_id", "inventory_item_id"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    purchase_order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    line_no: Mapped[int] = mapped_column(Integer)
    inventory_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    uom_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    ordered_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    received_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    returned_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    tax_code_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'open'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class GoodsReceipt(Base):
    __tablename__ = "goods_receipt"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "receipt_number", name="uq_goods_receipt_number"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_goods_receipt_scope_id"),
        Index("ix_goods_receipt_property", "tenant_id", "property_id"),
        Index("ix_goods_receipt_order", "tenant_id", "purchase_order_id"),
        Index("ix_goods_receipt_supplier", "tenant_id", "supplier_id"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    purchase_order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    warehouse_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    receipt_number: Mapped[str] = mapped_column(String(40))
    received_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    posted_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class GoodsReceiptLine(Base):
    __tablename__ = "goods_receipt_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "goods_receipt_id", "line_no", name="uq_goods_receipt_line"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_goods_receipt_line_scope_id"),
        CheckConstraint("received_quantity > 0 AND unit_cost >= 0 AND total_cost >= 0", name="ck_receipt_line_amounts"),
        Index("ix_receipt_line_receipt", "tenant_id", "goods_receipt_id"),
        Index("ix_receipt_line_order_line", "tenant_id", "purchase_order_line_id"),
        Index("ix_receipt_line_movement", "tenant_id", "stock_movement_id"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    goods_receipt_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    purchase_order_line_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    inventory_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    uom_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    location_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    stock_movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    line_no: Mapped[int] = mapped_column(Integer)
    received_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    total_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'received'"))


class SupplierInvoice(Base):
    __tablename__ = "supplier_invoice"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "supplier_id", "invoice_number", name="uq_supplier_invoice_number"),
        UniqueConstraint("tenant_id", "id", name="uq_supplier_invoice_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_supplier_invoice_scope_id"),
        CheckConstraint("due_date IS NULL OR due_date >= invoice_date", name="ck_invoice_dates"),
        CheckConstraint("total_amount >= 0 AND tax_amount >= 0", name="ck_invoice_amounts"),
        CheckConstraint(
            "status IN ('draft','submitted','approved','posted','paid','cancelled')", name="ck_invoice_status"
        ),
        Index("ix_supplier_invoice_property", "tenant_id", "property_id"),
        Index("ix_supplier_invoice_supplier", "tenant_id", "supplier_id"),
        Index("ix_supplier_invoice_order", "tenant_id", "purchase_order_id"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    purchase_order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    goods_receipt_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    finance_ap_invoice_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    invoice_number: Mapped[str] = mapped_column(String(80))
    invoice_date: Mapped[date] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SupplierInvoiceLine(Base):
    __tablename__ = "supplier_invoice_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "supplier_invoice_id", "line_no", name="uq_supplier_invoice_line"),
        CheckConstraint("quantity > 0 AND unit_cost >= 0 AND tax_amount >= 0", name="ck_invoice_line_amounts"),
        Index("ix_invoice_line_invoice", "tenant_id", "supplier_invoice_id"),
        Index("ix_invoice_line_order_line", "tenant_id", "purchase_order_line_id"),
        Index("ix_invoice_line_receipt_line", "tenant_id", "goods_receipt_line_id"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    supplier_invoice_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    purchase_order_line_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    goods_receipt_line_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    inventory_item_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    uom_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    tax_code_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    expense_account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    line_no: Mapped[int] = mapped_column(Integer)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))


class SupplierReturn(Base):
    __tablename__ = "supplier_return"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "return_number", name="uq_supplier_return_number"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_supplier_return_scope_id"),
        Index("ix_supplier_return_property", "tenant_id", "property_id"),
        Index("ix_supplier_return_supplier", "tenant_id", "supplier_id"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    goods_receipt_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    return_number: Mapped[str] = mapped_column(String(40))
    return_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    posted_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SupplierReturnLine(Base):
    __tablename__ = "supplier_return_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "supplier_return_id", "line_no", name="uq_supplier_return_line"),
        CheckConstraint("returned_quantity > 0 AND unit_cost >= 0 AND total_cost >= 0", name="ck_return_line_amounts"),
        Index("ix_return_line_return", "tenant_id", "supplier_return_id"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    supplier_return_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    goods_receipt_line_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    inventory_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    uom_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    location_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    stock_movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    line_no: Mapped[int] = mapped_column(Integer)
    returned_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    total_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))


class SupplierStatement(Base):
    __tablename__ = "supplier_statement"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "supplier_id", "statement_number", name="uq_supplier_statement"),
        CheckConstraint("period_end >= period_start AND statement_date >= period_end", name="ck_statement_period"),
        CheckConstraint("total_amount >= 0", name="ck_statement_amount"),
        Index("ix_statement_supplier", "tenant_id", "supplier_id"),
        Index("ix_statement_period", "tenant_id", "period_start", "period_end"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    statement_number: Mapped[str] = mapped_column(String(60))
    period_start: Mapped[date] = mapped_column(Date)
    period_end: Mapped[date] = mapped_column(Date)
    statement_date: Mapped[date] = mapped_column(Date)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SupplierPaymentRequest(Base):
    __tablename__ = "supplier_payment_request"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payment_request_amount"),
        Index("ix_payment_request_property", "tenant_id", "property_id"),
        Index("ix_payment_request_supplier", "tenant_id", "supplier_id"),
        Index("ix_payment_request_invoice", "tenant_id", "supplier_invoice_id"),
        {"schema": "procurement"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    supplier_invoice_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    finance_payment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
