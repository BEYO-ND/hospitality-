"""Restaurant and POS models - menus (DB-06, part 1)."""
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
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class OrderStatus(Base):
    __tablename__ = "order_status"
    __table_args__ = (
        CheckConstraint("(code IN ('completed','cancelled','voided')) = is_terminal", name="ck_order_status_flags"),
        {"schema": "restaurant"},
    )

    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    is_terminal: Mapped[bool] = mapped_column()
    requires_kitchen: Mapped[bool] = mapped_column()
    sort_order: Mapped[int] = mapped_column(Integer)


class Outlet(Base):
    __tablename__ = "outlet"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "code", name="uq_outlet_code"),
        UniqueConstraint("tenant_id", "id", name="uq_outlet_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_outlet_scope_id"),
        CheckConstraint("outlet_type IN ('restaurant','bar','cafe','room_service','banquet','other')", name="ck_outlet_type"),
        CheckConstraint("status IN ('active','inactive')", name="ck_outlet_status"),
        Index("ix_outlet_property", "tenant_id", "property_id"),
        Index("ix_outlet_code", "tenant_id", "property_id", "code"),
        Index("ix_outlet_department", "tenant_id", "department_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    department_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    outlet_type: Mapped[str] = mapped_column(String(30))
    service_charge_policy_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Menu(Base):
    __tablename__ = "menu"
    __table_args__ = (
        UniqueConstraint("tenant_id", "outlet_id", "code", "effective_from", name="uq_menu_code"),
        UniqueConstraint("tenant_id", "id", name="uq_menu_tenant_id"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_menu_dates"),
        CheckConstraint("status IN ('draft','active','inactive')", name="ck_menu_status"),
        Index("ix_menu_outlet", "tenant_id", "outlet_id"),
        Index("ix_menu_effective", "tenant_id", "property_id", "effective_from", "effective_to"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    outlet_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    menu_type: Mapped[str] = mapped_column(String(30))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MenuSection(Base):
    __tablename__ = "menu_section"
    __table_args__ = (
        UniqueConstraint("tenant_id", "menu_id", "code", name="uq_menu_section_code"),
        UniqueConstraint("tenant_id", "id", name="uq_menu_section_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_menu_section_status"),
        Index("ix_menu_section_menu", "tenant_id", "menu_id", "sort_order"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    menu_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    sort_order: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MenuItem(Base):
    __tablename__ = "menu_item"
    __table_args__ = (
        UniqueConstraint("tenant_id", "outlet_id", "code", name="uq_menu_item_code"),
        UniqueConstraint("tenant_id", "id", name="uq_menu_item_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_menu_item_status"),
        Index("ix_menu_item_outlet", "tenant_id", "outlet_id"),
        Index("ix_menu_item_inventory", "tenant_id", "inventory_item_id"),
        Index("ix_menu_item_tax_code", "tenant_id", "tax_code_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    outlet_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    item_type: Mapped[str] = mapped_column(String(30))
    is_stock_tracked: Mapped[bool] = mapped_column(server_default=text("false"))
    inventory_item_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    tax_code_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MenuItemPrice(Base):
    __tablename__ = "menu_item_price"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_item_price_amount"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_item_price_dates"),
        Index("ix_item_price_item", "tenant_id", "menu_item_id", "effective_from"),
        Index("ix_item_price_menu", "tenant_id", "menu_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    outlet_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    menu_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    menu_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MenuSectionItem(Base):
    __tablename__ = "menu_section_item"
    __table_args__ = (
        UniqueConstraint("tenant_id", "menu_section_id", "menu_item_id", name="uq_section_item"),
        CheckConstraint("status IN ('active','inactive')", name="ck_section_item_status"),
        Index("ix_section_item_section", "tenant_id", "menu_section_id", "sort_order"),
        Index("ix_section_item_item", "tenant_id", "menu_item_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    menu_section_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    menu_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    sort_order: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SalesOrder(Base):
    __tablename__ = "sales_order"
    __table_args__ = (
        UniqueConstraint("tenant_id", "outlet_id", "order_number", name="uq_sales_order_number"),
        UniqueConstraint("tenant_id", "id", name="uq_sales_order_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_sales_order_scope_id"),
        CheckConstraint(
            "subtotal_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0",
            name="ck_sales_order_amounts",
        ),
        CheckConstraint("status_code <> 'completed' OR completed_at IS NOT NULL", name="ck_sales_order_completion"),
        CheckConstraint("status_code NOT IN ('cancelled','voided') OR cancelled_at IS NOT NULL", name="ck_sales_order_cancel"),
        Index("ix_sales_order_outlet", "tenant_id", "outlet_id", "ordered_at"),
        Index("ix_sales_order_guest", "tenant_id", "guest_profile_id"),
        Index("ix_sales_order_folio", "tenant_id", "folio_id"),
        Index("ix_sales_order_status", "tenant_id", "status_code", "ordered_at"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    outlet_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    order_number: Mapped[str] = mapped_column(String(40))
    order_type: Mapped[str] = mapped_column(String(30))
    customer_type: Mapped[str] = mapped_column(String(30))
    source: Mapped[str] = mapped_column(String(30), server_default=text("'pos'"))
    guest_profile_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reservation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    folio_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status_code: Mapped[str] = mapped_column(String(30), ForeignKey("restaurant.order_status.code"))
    table_reference: Mapped[str | None] = mapped_column(String(40), nullable=True)
    ordered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    subtotal_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    service_charge_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OrderLine(Base):
    __tablename__ = "order_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "sales_order_id", "idempotency_key", name="uq_order_line_idempotency"),
        UniqueConstraint("tenant_id", "sales_order_id", "line_no", name="uq_order_line_no"),
        UniqueConstraint("tenant_id", "id", name="uq_order_line_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_order_line_scope_id"),
        CheckConstraint(
            "quantity > 0 AND unit_price >= 0 AND discount_amount >= 0 AND tax_amount >= 0", name="ck_order_line_amounts"
        ),
        Index("ix_order_line_order", "tenant_id", "sales_order_id", "line_no"),
        Index("ix_order_line_item", "tenant_id", "menu_item_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    sales_order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    idempotency_key: Mapped[str] = mapped_column(String(120))
    line_no: Mapped[int] = mapped_column(Integer)
    menu_item_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    meal_package_revision_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    recipe_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    description: Mapped[str] = mapped_column(String(255))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OrderLineTax(Base):
    __tablename__ = "order_line_tax"
    __table_args__ = (
        UniqueConstraint("tenant_id", "order_line_id", "tax_code_id", "calculation_order", name="uq_order_line_tax"),
        CheckConstraint("tax_rate >= 0 AND tax_amount >= 0", name="ck_order_line_tax_amount"),
        Index("ix_order_line_tax_line", "tenant_id", "order_line_id", "calculation_order"),
        Index("ix_order_line_tax_code", "tenant_id", "tax_code_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    order_line_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    tax_code_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    calculation_order: Mapped[int] = mapped_column(Integer)
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(12, 6))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OrderDiscount(Base):
    __tablename__ = "order_discount"
    __table_args__ = (
        Index("ix_order_discount_order", "tenant_id", "sales_order_id"),
        Index("ix_order_discount_line", "tenant_id", "order_line_id"),
        Index("ix_order_discount_code", "tenant_id", "code"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    sales_order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    order_line_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    applied_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    code: Mapped[str] = mapped_column(String(40))
    discount_type: Mapped[str] = mapped_column(String(20))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class KitchenTicket(Base):
    __tablename__ = "kitchen_ticket"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_kitchen_ticket_scope_id"),
        Index("ix_kitchen_ticket_order", "tenant_id", "sales_order_id"),
        Index("ix_kitchen_ticket_station_status", "tenant_id", "station", "status", "created_at"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    sales_order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    station: Mapped[str] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class KitchenTicketLine(Base):
    __tablename__ = "kitchen_ticket_line"
    __table_args__ = (
        UniqueConstraint("tenant_id", "kitchen_ticket_id", "order_line_id", name="uq_ticket_line"),
        CheckConstraint("quantity > 0 AND prepared_quantity >= 0 AND prepared_quantity <= quantity", name="ck_ticket_line_quantity"),
        Index("ix_ticket_line_ticket", "tenant_id", "kitchen_ticket_id", "status"),
        Index("ix_ticket_line_order_line", "tenant_id", "order_line_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    kitchen_ticket_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    order_line_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    prepared_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IngredientConsumption(Base):
    __tablename__ = "ingredient_consumption"
    __table_args__ = (
        Index("ix_ingredient_consumption_order_line", "tenant_id", "order_line_id"),
        Index("ix_ingredient_consumption_item", "tenant_id", "inventory_item_id"),
        Index("ix_ingredient_consumption_movement", "tenant_id", "stock_movement_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    order_line_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    recipe_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    inventory_item_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    uom_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    stock_movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class WasteRecord(Base):
    __tablename__ = "waste_record"
    __table_args__ = (
        Index("ix_waste_outlet", "tenant_id", "outlet_id", "occurred_at"),
        Index("ix_waste_item", "tenant_id", "inventory_item_id"),
        Index("ix_waste_reason", "tenant_id", "reason", "occurred_at"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    outlet_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    inventory_item_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    menu_item_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    uom_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    stock_movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    cost_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    reason: Mapped[str] = mapped_column(String(40))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RestaurantPayment(Base):
    __tablename__ = "payment"
    __table_args__ = (
        UniqueConstraint("tenant_id", "sales_order_id", "idempotency_key", name="uq_restaurant_payment_idempotency"),
        UniqueConstraint("tenant_id", "id", name="uq_restaurant_payment_tenant_id"),
        CheckConstraint("amount > 0", name="ck_restaurant_payment_amount"),
        CheckConstraint("method <> 'folio_charge' OR folio_payment_id IS NOT NULL", name="ck_folio_payment_method"),
        CheckConstraint("status IN ('captured','voided','refunded')", name="ck_restaurant_payment_status"),
        Index("ix_restaurant_payment_order", "tenant_id", "sales_order_id", "paid_at"),
        Index("ix_restaurant_payment_folio", "tenant_id", "folio_payment_id"),
        Index("ix_restaurant_payment_status", "tenant_id", "status"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    sales_order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    folio_payment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(120))
    method: Mapped[str] = mapped_column(String(30))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'captured'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FolioChargeRequest(Base):
    __tablename__ = "folio_charge_request"
    __table_args__ = (
        UniqueConstraint("tenant_id", "sales_order_id", "folio_id", "idempotency_key", name="uq_folio_charge_request"),
        CheckConstraint("amount > 0", name="ck_folio_charge_amount"),
        CheckConstraint("status IN ('pending','posted','rejected','cancelled')", name="ck_folio_charge_status"),
        Index("ix_folio_charge_order", "tenant_id", "sales_order_id"),
        Index("ix_folio_charge_folio", "tenant_id", "folio_id"),
        Index("ix_folio_charge_status", "tenant_id", "status", "created_at"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    sales_order_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    folio_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    guest_profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    idempotency_key: Mapped[str] = mapped_column(String(120))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
