"""Restaurant meal packages and recipes (DB-07, R-20)."""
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


class MealPackage(Base):
    """Editable current package state (R-20)."""

    __tablename__ = "meal_package"
    __table_args__ = (
        UniqueConstraint("tenant_id", "outlet_id", "code", name="uq_meal_package_code"),
        UniqueConstraint("tenant_id", "id", name="uq_meal_package_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_meal_package_scope_id"),
        CheckConstraint("current_price_amount >= 0", name="ck_meal_package_price"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_meal_package_dates"),
        CheckConstraint("status IN ('draft','active','inactive')", name="ck_meal_package_status"),
        Index("ix_meal_package_outlet", "tenant_id", "outlet_id"),
        Index("ix_meal_package_code", "tenant_id", "outlet_id", "code"),
        Index("ix_meal_package_effective", "tenant_id", "effective_from", "effective_to"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    outlet_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    current_price_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    current_revision_no: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    tax_code_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MealPackageRevision(Base):
    """Immutable snapshot appended on every package edit (R-20)."""

    __tablename__ = "meal_package_revision"
    __table_args__ = (
        UniqueConstraint("tenant_id", "meal_package_id", "revision_no", name="uq_meal_package_revision"),
        UniqueConstraint("tenant_id", "id", name="uq_meal_package_revision_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_meal_package_revision_scope_id"),
        CheckConstraint("price_amount >= 0", name="ck_meal_package_revision_price"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_meal_package_revision_dates"),
        Index("ix_package_revision_package", "tenant_id", "meal_package_id", "revision_no"),
        Index("ix_package_revision_changed", "tenant_id", "changed_at"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    meal_package_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    revision_no: Mapped[int] = mapped_column(Integer)
    code_snapshot: Mapped[str] = mapped_column(String(40))
    name_snapshot: Mapped[str] = mapped_column(String(160))
    description_snapshot: Mapped[str | None] = mapped_column(Text, nullable=True)
    price_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    tax_code_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status_snapshot: Mapped[str] = mapped_column(String(20))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    change_reason: Mapped[str | None] = mapped_column(String(160), nullable=True)
    changed_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class MealPackageItem(Base):
    __tablename__ = "meal_package_item"
    __table_args__ = (
        UniqueConstraint("tenant_id", "meal_package_id", "menu_item_id", name="uq_meal_package_item"),
        CheckConstraint("quantity > 0", name="ck_meal_package_item_quantity"),
        CheckConstraint("status IN ('active','inactive')", name="ck_meal_package_item_status"),
        Index("ix_package_item_package", "tenant_id", "meal_package_id", "sort_order"),
        Index("ix_package_item_menu_item", "tenant_id", "menu_item_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    meal_package_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    menu_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    sort_order: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MealPackageRevisionItem(Base):
    __tablename__ = "meal_package_revision_item"
    __table_args__ = (
        UniqueConstraint("tenant_id", "meal_package_revision_id", "menu_item_id", name="uq_package_revision_item"),
        CheckConstraint("quantity > 0 AND unit_price_snapshot >= 0", name="ck_package_revision_item"),
        Index("ix_package_revision_item_revision", "tenant_id", "meal_package_revision_id", "sort_order"),
        Index("ix_package_revision_item_menu_item", "tenant_id", "menu_item_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    meal_package_revision_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    menu_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_price_snapshot: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    sort_order: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Recipe(Base):
    __tablename__ = "recipe"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "code", name="uq_recipe_code"),
        UniqueConstraint("tenant_id", "id", name="uq_recipe_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_recipe_scope_id"),
        CheckConstraint("status IN ('draft','active','inactive')", name="ck_recipe_status"),
        Index("ix_recipe_property", "tenant_id", "property_id"),
        Index("ix_recipe_outlet", "tenant_id", "outlet_id"),
        Index("ix_recipe_code", "tenant_id", "property_id", "code"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    outlet_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    current_version_no: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RecipeVersion(Base):
    __tablename__ = "recipe_version"
    __table_args__ = (
        UniqueConstraint("tenant_id", "recipe_id", "version_no", name="uq_recipe_version"),
        UniqueConstraint("tenant_id", "id", name="uq_recipe_version_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_recipe_version_scope_id"),
        CheckConstraint("yield_quantity > 0", name="ck_recipe_version_yield"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_recipe_version_dates"),
        CheckConstraint("status IN ('draft','active','expired')", name="ck_recipe_version_status"),
        Index("ix_recipe_version_recipe", "tenant_id", "recipe_id", "version_no"),
        Index("ix_recipe_version_effective", "tenant_id", "property_id", "effective_from", "effective_to"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    recipe_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    version_no: Mapped[int] = mapped_column(Integer)
    yield_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    uom_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RecipeVersionIngredient(Base):
    __tablename__ = "recipe_version_ingredient"
    __table_args__ = (
        UniqueConstraint("tenant_id", "recipe_version_id", "inventory_item_id", name="uq_recipe_version_ingredient"),
        CheckConstraint("quantity > 0 AND unit_cost >= 0 AND waste_factor >= 0", name="ck_recipe_ingredient_quantity"),
        Index("ix_recipe_ingredient_version", "tenant_id", "recipe_version_id", "sort_order"),
        Index("ix_recipe_ingredient_item", "tenant_id", "inventory_item_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    recipe_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    inventory_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    uom_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    waste_factor: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    sort_order: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MenuItemRecipe(Base):
    __tablename__ = "menu_item_recipe"
    __table_args__ = (
        UniqueConstraint("tenant_id", "menu_item_id", "recipe_version_id", "effective_from", name="uq_menu_item_recipe"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_menu_item_recipe_dates"),
        CheckConstraint("status IN ('active','inactive')", name="ck_menu_item_recipe_status"),
        Index("ix_menu_item_recipe_item", "tenant_id", "menu_item_id", "effective_from"),
        Index("ix_menu_item_recipe_version", "tenant_id", "recipe_version_id"),
        {"schema": "restaurant"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    menu_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    recipe_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
