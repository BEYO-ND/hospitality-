"""Inventory models - master data (DB-08, part 1)."""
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


class Category(Base):
    __tablename__ = "category"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_category_code"),
        UniqueConstraint("tenant_id", "id", name="uq_category_tenant_id"),
        CheckConstraint("parent_category_id <> id", name="ck_category_no_self_parent"),
        CheckConstraint("status IN ('active','inactive')", name="ck_category_status"),
        Index("ix_category_parent", "tenant_id", "parent_category_id"),
        Index("ix_category_code", "tenant_id", "code"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    parent_category_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Uom(Base):
    __tablename__ = "uom"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_uom_code"),
        UniqueConstraint("tenant_id", "id", name="uq_uom_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_uom_status"),
        Index("ix_uom_code", "tenant_id", "code"),
        Index("ix_uom_dimension", "tenant_id", "dimension"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(120))
    dimension: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UomConversion(Base):
    __tablename__ = "uom_conversion"
    __table_args__ = (
        UniqueConstraint("tenant_id", "from_uom_id", "to_uom_id", "effective_from", name="uq_uom_conversion"),
        CheckConstraint("from_uom_id <> to_uom_id AND factor > 0", name="ck_uom_conversion"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_uom_conversion_dates"),
        Index("ix_uom_conversion_from", "tenant_id", "from_uom_id"),
        Index("ix_uom_conversion_to", "tenant_id", "to_uom_id"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    from_uom_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    to_uom_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    factor: Mapped[Decimal] = mapped_column(Numeric(18, 6))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Item(Base):
    __tablename__ = "item"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_item_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_item_scope_id"),
        CheckConstraint("valuation_method IN ('weighted_average','fifo')", name="ck_item_valuation_method"),
        CheckConstraint("is_expiry_tracked = false OR is_batch_tracked = true", name="ck_item_tracking"),
        CheckConstraint("standard_cost IS NULL OR standard_cost >= 0", name="ck_item_costs"),
        Index("ix_item_category", "tenant_id", "category_id"),
        Index("ix_item_property", "tenant_id", "property_id"),
        Index("ix_item_code", "tenant_id", "code"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    category_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    base_uom_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(60))
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    valuation_method: Mapped[str] = mapped_column(String(30), server_default=text("'weighted_average'"))
    is_stock_tracked: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    is_batch_tracked: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    is_expiry_tracked: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    reorder_level: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    standard_cost: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Warehouse(Base):
    __tablename__ = "warehouse"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "code", name="uq_warehouse_code"),
        UniqueConstraint("tenant_id", "id", name="uq_warehouse_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_warehouse_scope_id"),
        Index("ix_warehouse_property", "tenant_id", "property_id"),
        Index("ix_warehouse_code", "tenant_id", "property_id", "code"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("property.property.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    warehouse_type: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Location(Base):
    __tablename__ = "location"
    __table_args__ = (
        UniqueConstraint("tenant_id", "warehouse_id", "code", name="uq_location_code"),
        UniqueConstraint("tenant_id", "id", name="uq_location_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_location_scope_id"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    warehouse_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Batch(Base):
    __tablename__ = "batch"
    __table_args__ = (
        UniqueConstraint("tenant_id", "item_id", "batch_number", name="uq_batch_number"),
        UniqueConstraint("tenant_id", "id", name="uq_batch_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_batch_scope_id"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    batch_number: Mapped[str] = mapped_column(String(80))
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StockMovement(Base):
    __tablename__ = "stock_movement"
    __table_args__ = (
        UniqueConstraint("tenant_id", "source_module", "idempotency_key", name="uq_stock_movement_idempotency"),
        UniqueConstraint("tenant_id", "id", name="uq_stock_movement_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_stock_movement_scope_id"),
        CheckConstraint("quantity <> 0", name="ck_movement_quantity"),
        CheckConstraint("unit_cost >= 0", name="ck_movement_cost"),
        CheckConstraint(
            "(movement_type IN ('receipt','transfer_in') AND quantity > 0) "
            "OR (movement_type IN ('issue','transfer_out','consumption') AND quantity < 0) "
            "OR movement_type IN ('adjustment','count_adjustment','reversal')",
            name="ck_movement_balance_effect",
        ),
        CheckConstraint("reversal_of_movement_id <> id", name="ck_movement_no_self_reversal"),
        Index("ix_movement_item_date", "tenant_id", "item_id", "movement_date"),
        Index("ix_movement_warehouse_date", "tenant_id", "warehouse_id", "movement_date"),
        Index("ix_movement_batch", "tenant_id", "batch_id"),
        Index("ix_movement_source", "tenant_id", "source_module", "source_id"),
        Index("ix_movement_transfer", "tenant_id", "transfer_group_id"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    idempotency_key: Mapped[str] = mapped_column(String(120))
    movement_type: Mapped[str] = mapped_column(String(30))
    source_module: Mapped[str] = mapped_column(String(40))
    source_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    source_event_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    warehouse_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    location_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    uom_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    total_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    transfer_group_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reversal_of_movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    movement_date: Mapped[date] = mapped_column(Date)
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StockBalance(Base):
    __tablename__ = "stock_balance"
    __table_args__ = (
        CheckConstraint("average_cost >= 0", name="ck_balance_cost"),
        Index("ix_balance_item", "tenant_id", "item_id"),
        Index("ix_balance_warehouse", "tenant_id", "warehouse_id"),
        Index("ix_balance_batch", "tenant_id", "batch_id"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    warehouse_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    location_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    average_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    last_movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CostLayer(Base):
    __tablename__ = "cost_layer"
    __table_args__ = (
        UniqueConstraint("tenant_id", "receipt_movement_id", name="uq_cost_layer_receipt"),
        UniqueConstraint("tenant_id", "id", name="uq_cost_layer_tenant_id"),
        CheckConstraint("quantity_opening > 0 AND quantity_remaining >= 0 AND quantity_remaining <= quantity_opening", name="ck_cost_layer_quantity"),
        CheckConstraint("unit_cost >= 0", name="ck_cost_layer_cost"),
        Index("ix_cost_layer_item", "tenant_id", "item_id", "received_at"),
        Index("ix_cost_layer_warehouse", "tenant_id", "warehouse_id"),
        Index("ix_cost_layer_status", "tenant_id", "status"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    warehouse_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    receipt_movement_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    quantity_opening: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    quantity_remaining: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'open'"))


class StockCount(Base):
    __tablename__ = "stock_count"
    __table_args__ = (
        UniqueConstraint("tenant_id", "warehouse_id", "count_number", name="uq_stock_count_number"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_stock_count_scope_id"),
        CheckConstraint("status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL)", name="ck_stock_count_post"),
        Index("ix_stock_count_warehouse", "tenant_id", "warehouse_id", "counted_at"),
        Index("ix_stock_count_status", "tenant_id", "status"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    warehouse_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    count_number: Mapped[str] = mapped_column(String(60))
    counted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    posted_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StockCountLine(Base):
    __tablename__ = "stock_count_line"
    __table_args__ = (
        CheckConstraint(
            "counted_quantity >= 0 AND system_quantity >= 0 AND unit_cost >= 0", name="ck_count_line_quantity"
        ),
        Index("ix_count_line_count", "tenant_id", "stock_count_id"),
        Index("ix_count_line_item", "tenant_id", "item_id"),
        Index("ix_count_line_variance", "tenant_id", "variance_quantity"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    stock_count_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    location_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    counted_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    system_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    variance_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    adjustment_movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class ReorderRule(Base):
    __tablename__ = "reorder_rule"
    __table_args__ = (
        CheckConstraint("reorder_level >= 0 AND reorder_quantity > 0", name="ck_reorder_quantities"),
        Index("ix_reorder_item", "tenant_id", "item_id", "status"),
        Index("ix_reorder_warehouse", "tenant_id", "warehouse_id"),
        Index("ix_reorder_property", "tenant_id", "property_id"),
        {"schema": "inventory"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    warehouse_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reorder_level: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    reorder_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
