"""Integration infrastructure models (DB-15)."""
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


class OutboxEvent(Base):
    __tablename__ = "outbox_event"
    __table_args__ = (
        UniqueConstraint("tenant_id", "event_id", name="uq_outbox_event"),
        CheckConstraint("event_version > 0", name="ck_outbox_event_version"),
        CheckConstraint("attempts >= 0", name="ck_outbox_event_attempts"),
        CheckConstraint("status IN ('pending','published','failed','dead_letter')", name="ck_outbox_event_status"),
        CheckConstraint("status <> 'published' OR published_at IS NOT NULL", name="ck_outbox_event_published"),
        CheckConstraint("status <> 'dead_letter' OR dead_letter_reason IS NOT NULL", name="ck_outbox_event_dead_letter"),
        CheckConstraint("status <> 'failed' OR next_attempt_at IS NOT NULL", name="ck_outbox_event_retry"),
        Index("ix_outbox_event_tenant", "tenant_id"),
        Index("ix_outbox_event_status", "tenant_id", "status"),
        Index("ix_outbox_event_property", "tenant_id", "property_id"),
        Index("ix_outbox_event_attempts", "tenant_id", "attempts"),
        {"schema": "integrations"},
    )

    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    event_type: Mapped[str] = mapped_column(String(120))
    event_version: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    property_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    aggregate_type: Mapped[str] = mapped_column(String(80))
    aggregate_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    payload: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    dead_letter_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class OutboxDeadLetter(Base):
    __tablename__ = "outbox_dead_letter"
    __table_args__ = (
        UniqueConstraint("tenant_id", "event_id", name="uq_outbox_dead_letter_event"),
        UniqueConstraint("tenant_id", "id", name="uq_outbox_dead_letter_tenant_id"),
        Index("ix_outbox_dead_letter_event", "tenant_id", "event_id"),
        {"schema": "integrations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    reason: Mapped[str] = mapped_column(Text)
    dead_lettered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IntegrationConnection(Base):
    __tablename__ = "integration_connection"
    __table_args__ = (
        UniqueConstraint("tenant_id", "provider", "name", name="uq_integration_connection"),
        UniqueConstraint("tenant_id", "id", name="uq_integration_connection_tenant_id"),
        Index("ix_integration_connection_tenant", "tenant_id", "provider"),
        {"schema": "integrations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    provider: Mapped[str] = mapped_column(String(60))
    name: Mapped[str] = mapped_column(String(160))
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
    config: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class WebhookEndpoint(Base):
    __tablename__ = "webhook_endpoint"
    __table_args__ = (
        UniqueConstraint("tenant_id", "endpoint_url", name="uq_webhook_endpoint_url"),
        UniqueConstraint("tenant_id", "id", name="uq_webhook_endpoint_tenant_id"),
        CheckConstraint("secret_ref <> ''", name="ck_webhook_endpoint_secret"),
        Index("ix_webhook_endpoint_connection", "tenant_id", "integration_connection_id"),
        Index("ix_webhook_endpoint_active", "tenant_id", "is_active"),
        {"schema": "integrations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    integration_connection_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    endpoint_url: Mapped[str] = mapped_column(String(500))
    secret_ref: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class WebhookDelivery(Base):
    __tablename__ = "webhook_delivery"
    __table_args__ = (
        UniqueConstraint("tenant_id", "event_id", "endpoint_id", name="uq_webhook_delivery"),
        UniqueConstraint("tenant_id", "id", name="uq_webhook_delivery_tenant_id"),
        CheckConstraint("status IN ('pending','succeeded','failed')", name="ck_webhook_delivery_status"),
        CheckConstraint("attempts >= 0", name="ck_webhook_delivery_attempts"),
        Index("ix_webhook_delivery_event", "tenant_id", "event_id"),
        Index("ix_webhook_delivery_endpoint", "tenant_id", "endpoint_id"),
        {"schema": "integrations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    endpoint_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    response_status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IntegrationLog(Base):
    __tablename__ = "integration_log"
    __table_args__ = (
        UniqueConstraint("tenant_id", "integration_connection_id", "action", "occurred_at", name="uq_integration_log"),
        UniqueConstraint("tenant_id", "id", name="uq_integration_log_tenant_id"),
        CheckConstraint("status IN ('success','failure')", name="ck_integration_log_status"),
        CheckConstraint("target_type IS NULL OR target_id IS NOT NULL", name="ck_integration_log_target"),
        Index("ix_integration_log_connection", "tenant_id", "integration_connection_id"),
        {"schema": "integrations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    integration_connection_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    action: Mapped[str] = mapped_column(String(120))
    target_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    target_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20))
    message: Mapped[str] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BackgroundJob(Base):
    __tablename__ = "background_job"
    __table_args__ = (
        UniqueConstraint("tenant_id", "job_type", name="uq_background_job"),
        UniqueConstraint("tenant_id", "id", name="uq_background_job_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_background_job_status"),
        Index("ix_background_job_tenant", "tenant_id", "status"),
        {"schema": "integrations"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    job_type: Mapped[str] = mapped_column(String(80))
    schedule: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
