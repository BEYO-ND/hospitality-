"""Notification models (DB-15)."""
import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class NotificationTemplate(Base):
    __tablename__ = "notification_template"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_notification_template_code"),
        UniqueConstraint("tenant_id", "id", name="uq_notification_template_tenant_id"),
        CheckConstraint("channel IN ('email','sms')", name="ck_notification_template_channel"),
        Index("ix_notification_template_code", "tenant_id", "code"),
        {"schema": "notifications"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(60))
    name: Mapped[str] = mapped_column(String(160))
    channel: Mapped[str] = mapped_column(String(20))
    subject_template: Mapped[str] = mapped_column(Text)
    body_template: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Notification(Base):
    __tablename__ = "notification"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_notification_tenant_id"),
        CheckConstraint("status IN ('draft','queued','sent','failed','dead_letter')", name="ck_notification_status"),
        Index("ix_notification_template", "tenant_id", "template_id"),
        Index("ix_notification_event", "tenant_id", "event_id"),
        {"schema": "notifications"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    template_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    event_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    recipient_code: Mapped[str] = mapped_column(String(160))
    payload: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'draft'"))
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class NotificationDelivery(Base):
    __tablename__ = "notification_delivery"
    __table_args__ = (
        UniqueConstraint("tenant_id", "notification_id", "channel", name="uq_notification_delivery"),
        UniqueConstraint("tenant_id", "id", name="uq_notification_delivery_tenant_id"),
        CheckConstraint("status IN ('pending','sent','failed','dead_letter')", name="ck_notification_delivery_status"),
        CheckConstraint("attempts >= 0", name="ck_notification_delivery_attempts"),
        CheckConstraint("status <> 'dead_letter' OR error_reason IS NOT NULL", name="ck_notification_delivery_dead_letter"),
        Index("ix_notification_delivery_notification", "tenant_id", "notification_id"),
        {"schema": "notifications"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    notification_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    channel: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
