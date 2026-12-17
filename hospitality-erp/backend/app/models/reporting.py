"""Reporting read models (R-18). Derived projections, never operational tables."""
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class OccupancyDaily(Base):
    __tablename__ = "occupancy_daily"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "stay_date", name="uq_occupancy_daily"),
        Index("ix_occupancy_daily_tenant_date", "tenant_id", "stay_date"),
        {"schema": "reporting"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    stay_date: Mapped[date] = mapped_column(Date)
    rooms_occupied: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RevenueDaily(Base):
    __tablename__ = "revenue_daily"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "business_date", "line_type", name="uq_revenue_daily"),
        Index("ix_revenue_daily_tenant_date", "tenant_id", "business_date"),
        {"schema": "reporting"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    business_date: Mapped[date] = mapped_column(Date)
    line_type: Mapped[str] = mapped_column(String(30))
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StockValue(Base):
    __tablename__ = "stock_value"
    __table_args__ = (
        UniqueConstraint("tenant_id", "item_id", "warehouse_id", name="uq_stock_value"),
        Index("ix_stock_value_tenant_item", "tenant_id", "item_id"),
        {"schema": "reporting"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    warehouse_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    value_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), server_default=text("0"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProjectionCheckpoint(Base):
    __tablename__ = "projection_checkpoint"
    __table_args__ = ({"schema": "reporting"},)

    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"), primary_key=True)
    consumer_name: Mapped[str] = mapped_column(String(80), primary_key=True)
    last_event_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    last_occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    processed_count: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
