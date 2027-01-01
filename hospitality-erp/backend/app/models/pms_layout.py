"""PMS building/floor layout models for the room planner."""
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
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
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.versioning import VersionedMixin


class Building(VersionedMixin, Base):
    __tablename__ = "building"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "code", name="uq_building_code"),
        UniqueConstraint("tenant_id", "id", name="uq_building_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_building_scope_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_building_status"),
        Index("ix_building_property", "tenant_id", "property_id"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(40), server_default=text("'building'"))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Floor(VersionedMixin, Base):
    __tablename__ = "floor"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "property_id", "building_id"],
            ["pms.building.tenant_id", "pms.building.property_id", "pms.building.id"],
            name="fk_floor_building_scope",
        ),
        UniqueConstraint("tenant_id", "property_id", "building_id", "code", name="uq_floor_code"),
        UniqueConstraint("tenant_id", "id", name="uq_floor_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_floor_scope_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_floor_status"),
        Index("ix_floor_building", "tenant_id", "building_id"),
        Index("ix_floor_property", "tenant_id", "property_id"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    building_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    level: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    sort_order: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class HotelFacility(VersionedMixin, Base):
    __tablename__ = "hotel_facility"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "code", name="uq_hotel_facility_code"),
        UniqueConstraint("tenant_id", "id", name="uq_hotel_facility_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_hotel_facility_scope_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_hotel_facility_status"),
        Index("ix_hotel_facility_property", "tenant_id", "property_id"),
        Index("ix_hotel_facility_floor", "tenant_id", "floor_id"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    building_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    floor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(40), server_default=text("'facility'"))  # pool, restaurant, spa, reception...
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RoomLayout(VersionedMixin, Base):
    __tablename__ = "room_layout"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_room_layout_tenant_id"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_room_layout_scope_id"),
        CheckConstraint("scope_type IN ('property','building','floor')", name="ck_room_layout_scope_type"),
        CheckConstraint("status IN ('draft','published','archived')", name="ck_room_layout_status"),
        Index("ix_room_layout_scope", "tenant_id", "property_id", "scope_type", "building_id", "floor_id"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    building_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    floor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    scope_type: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    version_no: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    canvas_width: Mapped[int] = mapped_column(Integer, server_default=text("1600"))
    canvas_height: Mapped[int] = mapped_column(Integer, server_default=text("900"))
    grid_size: Mapped[int] = mapped_column(Integer, server_default=text("10"))
    background: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RoomLayoutElement(VersionedMixin, Base):
    __tablename__ = "room_layout_element"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_room_layout_element_tenant_id"),
        CheckConstraint("element_type IN ('room','facility','shape','label','wall','door','window','corridor')", name="ck_rle_type"),
        CheckConstraint("ref_type IN ('room','facility','none')", name="ck_rle_ref_type"),
        Index("ix_rle_layout", "tenant_id", "layout_id"),
        Index("ix_rle_ref", "tenant_id", "ref_type", "ref_id"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    layout_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("pms.room_layout.id", ondelete="CASCADE"))
    element_type: Mapped[str] = mapped_column(String(30))
    ref_type: Mapped[str] = mapped_column(String(20), server_default=text("'none'"))
    ref_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    x: Mapped[float] = mapped_column(Numeric(12, 2), server_default=text("0"))
    y: Mapped[float] = mapped_column(Numeric(12, 2), server_default=text("0"))
    width: Mapped[float] = mapped_column(Numeric(12, 2), server_default=text("120"))
    height: Mapped[float] = mapped_column(Numeric(12, 2), server_default=text("80"))
    rotation: Mapped[float] = mapped_column(Numeric(8, 2), server_default=text("0"))
    z_index: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    shape: Mapped[str] = mapped_column(String(30), server_default=text("'rect'"))
    style: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    points: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # for polygon/custom shapes
    locked: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    visible: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RoomLayoutVersion(Base):
    __tablename__ = "room_layout_version"
    __table_args__ = (
        UniqueConstraint("tenant_id", "layout_id", "version_no", name="uq_room_layout_version"),
        Index("ix_room_layout_version_layout", "tenant_id", "layout_id"),
        {"schema": "pms"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    layout_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("pms.room_layout.id", ondelete="CASCADE"))
    version_no: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    snapshot: Mapped[dict] = mapped_column(JSONB)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
