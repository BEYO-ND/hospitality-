"""PMS models - accommodation inventory and pricing (DB-04, part 1)."""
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


class AccommodationCategory(Base):
    __tablename__ = "accommodation_category"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "code", name="uq_accommodation_category_code"),
        UniqueConstraint("tenant_id", "id", name="uq_category_tenant_id"),
        CheckConstraint("capacity_adults >= 1 AND capacity_children >= 0", name="ck_category_capacity"),
        CheckConstraint("status IN ('active','inactive')", name="ck_category_status"),
        Index("ix_category_property", "tenant_id", "property_id"),
        Index("ix_category_code", "tenant_id", "property_id", "code"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    category_type: Mapped[str] = mapped_column(String(30))
    capacity_adults: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    capacity_children: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AccommodationUnit(Base):
    __tablename__ = "accommodation_unit"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "code", name="uq_accommodation_unit_code"),
        UniqueConstraint("tenant_id", "id", name="uq_unit_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_unit_scope_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_unit_status"),
        Index("ix_unit_property", "tenant_id", "property_id"),
        Index("ix_unit_category", "tenant_id", "accommodation_category_id"),
        Index("ix_unit_code", "tenant_id", "property_id", "code"),
        Index("ix_unit_building", "tenant_id", "building_id"),
        Index("ix_unit_floor", "tenant_id", "floor_id"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accommodation_category_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    floor: Mapped[str | None] = mapped_column(String(20), nullable=True)
    building_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    floor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    area_sqm: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AccommodationUnitAttribute(Base):
    __tablename__ = "accommodation_unit_attribute"
    __table_args__ = (
        UniqueConstraint("tenant_id", "accommodation_unit_id", "key", name="uq_unit_attribute"),
        Index("ix_unit_attribute_unit", "tenant_id", "accommodation_unit_id"),
        Index("ix_unit_attribute_value", "value", postgresql_using="gin"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accommodation_unit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    key: Mapped[str] = mapped_column(String(80))
    value: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RatePlan(Base):
    __tablename__ = "rate_plan"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "code", name="uq_rate_plan_code"),
        UniqueConstraint("tenant_id", "id", name="uq_rate_plan_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_rate_plan_scope_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_rate_plan_status"),
        Index("ix_rate_plan_property", "tenant_id", "property_id"),
        Index("ix_rate_plan_code", "tenant_id", "property_id", "code"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("property.property.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RatePlanVersion(Base):
    __tablename__ = "rate_plan_version"
    __table_args__ = (
        UniqueConstraint("tenant_id", "rate_plan_id", "version_no", name="uq_rate_plan_version"),
        UniqueConstraint("tenant_id", "id", name="uq_rate_plan_version_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_rate_plan_version_scope_id"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_rate_plan_version_dates"),
        CheckConstraint("status IN ('draft','active','expired')", name="ck_rate_plan_version_status"),
        Index("ix_rate_plan_version_plan", "tenant_id", "rate_plan_id"),
        Index("ix_rate_plan_version_effective", "tenant_id", "property_id", "effective_from", "effective_to"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    rate_plan_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    version_no: Mapped[int] = mapped_column(Integer)
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    cancellation_policy: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Season(Base):
    __tablename__ = "season"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_season_tenant_id"),
        CheckConstraint("end_date >= start_date", name="ck_season_dates"),
        CheckConstraint("status IN ('active','inactive')", name="ck_season_status"),
        Index("ix_season_property_dates", "tenant_id", "property_id", "start_date", "end_date"),
        Index("ix_season_code", "tenant_id", "property_id", "code"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("property.property.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    priority: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Rate(Base):
    __tablename__ = "rate"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_rate_amount"),
        CheckConstraint("max_stay_nights IS NULL OR max_stay_nights >= min_stay_nights", name="ck_rate_stay_nights"),
        CheckConstraint("status IN ('active','inactive')", name="ck_rate_status"),
        Index("ix_rate_version", "tenant_id", "rate_plan_version_id"),
        Index("ix_rate_category", "tenant_id", "accommodation_category_id"),
        Index("ix_rate_season", "tenant_id", "season_id"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    rate_plan_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accommodation_category_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    season_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    min_stay_nights: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    max_stay_nights: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
