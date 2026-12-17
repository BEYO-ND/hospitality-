"""Operations models - housekeeping and maintenance foundation (DB-13, part 1)."""
import uuid
from datetime import date, datetime, time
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
    Time,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class HousekeepingStatus(Base):
    __tablename__ = "housekeeping_status"
    __table_args__ = (
        CheckConstraint("(code IN ('clean','inspected')) = is_available", name="ck_housekeeping_status_availability"),
        {"schema": "operations"},
    )

    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    is_available: Mapped[bool] = mapped_column()
    sort_order: Mapped[int] = mapped_column(Integer)


class AssetCondition(Base):
    __tablename__ = "asset_condition"
    __table_args__ = (
        CheckConstraint("(code <> 'out_of_service') = is_operational", name="ck_asset_condition_operational"),
        {"schema": "operations"},
    )

    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    is_operational: Mapped[bool] = mapped_column()
    sort_order: Mapped[int] = mapped_column(Integer)


class RoomStatus(Base):
    __tablename__ = "room_status"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "accommodation_unit_id", name="uq_room_status"),
        UniqueConstraint("tenant_id", "id", name="uq_room_status_tenant_id"),
        CheckConstraint("source IN ('housekeeping','pms','maintenance','manual')", name="ck_room_status_source"),
        Index("ix_room_status_property", "tenant_id", "property_id", "status_code"),
        Index("ix_room_status_unit", "tenant_id", "accommodation_unit_id"),
        {"schema": "operations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accommodation_unit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    status_code: Mapped[str] = mapped_column(String(30), ForeignKey("operations.housekeeping_status.code"))
    status_changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source: Mapped[str] = mapped_column(String(30), server_default=text("'housekeeping'"))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RoomStatusLog(Base):
    __tablename__ = "room_status_log"
    __table_args__ = (
        CheckConstraint("from_code <> to_code", name="ck_room_status_log_change"),
        Index("ix_room_status_log_unit", "tenant_id", "accommodation_unit_id", "occurred_at"),
        Index("ix_room_status_log_status", "tenant_id", "room_status_id", "occurred_at"),
        {"schema": "operations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accommodation_unit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    room_status_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    from_code: Mapped[str] = mapped_column(String(30), ForeignKey("operations.housekeeping_status.code"))
    to_code: Mapped[str] = mapped_column(String(30), ForeignKey("operations.housekeeping_status.code"))
    reason: Mapped[str | None] = mapped_column(String(120), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    changed_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class HousekeepingTaskType(Base):
    __tablename__ = "housekeeping_task_type"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_housekeeping_task_type_code"),
        UniqueConstraint("tenant_id", "id", name="uq_housekeeping_task_type_tenant_id"),
        CheckConstraint("default_duration_minutes >= 0", name="ck_task_type_duration"),
        CheckConstraint("status IN ('active','inactive')", name="ck_housekeeping_task_type_status"),
        Index("ix_housekeeping_task_type_code", "tenant_id", "code"),
        {"schema": "operations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    default_duration_minutes: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class HousekeepingSchedule(Base):
    __tablename__ = "housekeeping_schedule"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "schedule_number", name="uq_housekeeping_schedule_number"),
        UniqueConstraint("tenant_id", "id", name="uq_housekeeping_schedule_tenant_id"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_schedule_dates"),
        CheckConstraint("recurrence_rule IN ('daily','weekly','on_checkout','on_request','none')", name="ck_housekeeping_recurrence"),
        CheckConstraint("status IN ('active','inactive')", name="ck_housekeeping_schedule_status"),
        Index("ix_housekeeping_schedule_property", "tenant_id", "property_id", "effective_from"),
        Index("ix_housekeeping_schedule_unit", "tenant_id", "accommodation_unit_id"),
        Index("ix_housekeeping_schedule_type", "tenant_id", "task_type_id"),
        {"schema": "operations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accommodation_unit_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    accommodation_category_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    task_type_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    schedule_number: Mapped[str] = mapped_column(String(60))
    recurrence_rule: Mapped[str] = mapped_column(String(30))
    preferred_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class HousekeepingTask(Base):
    __tablename__ = "housekeeping_task"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "task_number", name="uq_housekeeping_task_number"),
        UniqueConstraint("tenant_id", "id", name="uq_housekeeping_task_tenant_id"),
        CheckConstraint("started_at IS NULL OR due_at IS NULL OR started_at >= due_at - interval '1 day'", name="ck_task_times"),
        CheckConstraint("status <> 'completed' OR completed_at IS NOT NULL", name="ck_task_complete"),
        CheckConstraint("status IN ('pending','assigned','in_progress','completed','cancelled')", name="ck_housekeeping_task_status"),
        CheckConstraint("priority IN ('low','normal','high','urgent')", name="ck_task_priority"),
        Index("ix_housekeeping_task_property", "tenant_id", "property_id", "status", "due_at"),
        Index("ix_housekeeping_task_unit", "tenant_id", "accommodation_unit_id", "created_at"),
        Index("ix_housekeeping_task_assignee", "tenant_id", "assigned_to_employee_id", "due_at"),
        {"schema": "operations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accommodation_unit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    task_type_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    schedule_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    task_number: Mapped[str] = mapped_column(String(60))
    source: Mapped[str] = mapped_column(String(30))
    source_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    priority: Mapped[str] = mapped_column(String(20), server_default=text("'normal'"))
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    assigned_to_employee_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RoomInspection(Base):
    __tablename__ = "room_inspection"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "inspection_number", name="uq_room_inspection_number"),
        UniqueConstraint("tenant_id", "id", name="uq_room_inspection_tenant_id"),
        CheckConstraint("status <> 'completed' OR inspected_at IS NOT NULL", name="ck_inspection_complete"),
        CheckConstraint("result IN ('pass','fail','conditional')", name="ck_inspection_result"),
        CheckConstraint("status IN ('draft','completed')", name="ck_room_inspection_status"),
        Index("ix_room_inspection_unit", "tenant_id", "accommodation_unit_id", "inspected_at"),
        Index("ix_room_inspection_task", "tenant_id", "housekeeping_task_id"),
        {"schema": "operations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    accommodation_unit_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    housekeeping_task_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    inspection_number: Mapped[str] = mapped_column(String(60))
    inspector_employee_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    inspected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    result: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RoomInspectionItem(Base):
    __tablename__ = "room_inspection_item"
    __table_args__ = (
        UniqueConstraint("tenant_id", "room_inspection_id", "line_no", name="uq_room_inspection_item"),
        CheckConstraint("result IN ('pass','fail','not_applicable')", name="ck_inspection_item_result"),
        {"schema": "operations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    room_inspection_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    line_no: Mapped[int] = mapped_column(Integer)
    item_name: Mapped[str] = mapped_column(String(160))
    result: Mapped[str] = mapped_column(String(20))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
