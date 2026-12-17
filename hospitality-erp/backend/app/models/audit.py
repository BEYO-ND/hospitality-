"""Audit model (DB-15): append-only platform audit log."""
import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class PlatformAuditLog(Base):
    """Append-only audit record.

    Tenant-scoped rows carry tenant_id. Platform-scope rows (tenant_id NULL) need
    the future platform-admin context; the current RLS policy fails closed for them.
    """

    __tablename__ = "platform_audit_log"
    __table_args__ = (
        CheckConstraint("result IN ('success','failure')", name="ck_platform_audit_result"),
        Index("ix_platform_audit_log_tenant", "tenant_id"),
        Index("ix_platform_audit_log_actor", "actor_id"),
        {"schema": "audit"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    action_code: Mapped[str] = mapped_column(String(120))
    resource_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    resource_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    result: Mapped[str] = mapped_column(String(20))
    details: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
