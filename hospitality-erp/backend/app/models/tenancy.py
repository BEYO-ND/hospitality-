"""Tenancy models (DB-01: tenant root and tenant settings)."""
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CHAR,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.versioning import VersionedMixin


class Tenant(VersionedMixin, Base):
    """Tenant root. Not tenant-owned: this table is the tenant boundary."""

    __tablename__ = "tenant"
    __table_args__ = (
        CheckConstraint(
            "status IN ('trial','active','suspended','cancelled')",
            name="ck_tenant_status",
        ),
        CheckConstraint("currency_code ~ '^[A-Z]{3}$'", name="ck_tenant_currency_code"),
        Index("ix_tenant_region", "region_code"),
        {"schema": "tenancy"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    region_code: Mapped[str] = mapped_column(String(40))
    currency_code: Mapped[str] = mapped_column(CHAR(3))
    timezone: Mapped[str] = mapped_column(String(80), server_default=text("'UTC'"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'trial'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class TenantSetting(VersionedMixin, Base):
    """Tenant-owned key/value settings. Protected by RLS."""

    __tablename__ = "tenant_setting"
    __table_args__ = (
        UniqueConstraint("tenant_id", "key", name="uq_tenant_setting"),
        Index("ix_tenant_setting_tenant", "tenant_id"),
        {"schema": "tenancy"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"), nullable=False
    )
    key: Mapped[str] = mapped_column(String(100))
    value: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Subscription(Base):
    __tablename__ = "subscription"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_subscription_tenant_id"),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="ck_subscription_dates"),
        CheckConstraint("status IN ('trial','active','suspended','cancelled','expired')", name="ck_subscription_status"),
        Index("ix_subscription_plan", "plan_id"),
        {"schema": "tenancy"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    plan_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("platform.plan.id"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'trial'"))
    billing_interval: Mapped[str] = mapped_column(String(20))
    base_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    currency_code: Mapped[str] = mapped_column(CHAR(3))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))


class SubscriptionPropertyFee(Base):
    __tablename__ = "subscription_property_fee"
    __table_args__ = (
        UniqueConstraint("tenant_id", "subscription_id", "property_id", "effective_from", name="uq_property_fee_active"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_property_fee_dates"),
        Index("ix_property_fee_subscription", "tenant_id", "subscription_id"),
        Index("ix_property_fee_property", "tenant_id", "property_id"),
        {"schema": "tenancy"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    subscription_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SubscriptionModule(Base):
    __tablename__ = "subscription_module"
    __table_args__ = (
        UniqueConstraint("tenant_id", "subscription_id", "module_id", name="uq_subscription_module"),
        CheckConstraint("disabled_at IS NULL OR enabled_at IS NULL OR disabled_at >= enabled_at", name="ck_module_dates"),
        Index("ix_subscription_module_subscription", "tenant_id", "subscription_id"),
        {"schema": "tenancy"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    subscription_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    module_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("platform.module.id"))
    is_enabled: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    enabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    disabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fee_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)


class SubscriptionChange(Base):
    __tablename__ = "subscription_change"
    __table_args__ = (
        CheckConstraint(
            "change_type IN ('plan_change','module_toggle','property_add','property_remove','status_change')",
            name="ck_subscription_change_type",
        ),
        Index("ix_subscription_change_subscription", "tenant_id", "subscription_id", "effective_at"),
        {"schema": "tenancy"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    subscription_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    change_type: Mapped[str] = mapped_column(String(40))
    from_value: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    to_value: Mapped[dict] = mapped_column(JSONB)
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
