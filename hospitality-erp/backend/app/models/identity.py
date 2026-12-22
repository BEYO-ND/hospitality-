"""Identity models (DB-03: global users and credentials, R-10)."""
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
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.versioning import VersionedMixin


class User(Base):
    """Global user identity. Not tenant-owned: one identity per email (R-10)."""

    __tablename__ = "user"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active','suspended','locked','deactivated')",
            name="ck_user_status",
        ),
        Index("uq_user_email", text("lower(email)"), unique=True),
        Index("ix_user_status", "status"),
        {"schema": "identity"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    email: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    timezone: Mapped[str] = mapped_column(String(80), server_default=text("'UTC'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    credential: Mapped["UserCredential"] = relationship(back_populates="user", uselist=False)


class UserCredential(Base):
    """Password credential for a global user. Never stores plaintext."""

    __tablename__ = "user_credential"
    __table_args__ = (
        CheckConstraint("failed_attempts >= 0", name="ck_credential_failed_attempts"),
        {"schema": "identity"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("identity.user.id"), unique=True, nullable=False
    )
    password_hash: Mapped[str] = mapped_column(String(255))
    password_changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    must_change_password: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    failed_attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped[User] = relationship(back_populates="credential")


class TenantMembership(VersionedMixin, Base):
    """Tenant-owned membership linking a global user to one tenant."""

    __tablename__ = "tenant_membership"
    __table_args__ = (
        UniqueConstraint("tenant_id", "user_id", name="uq_membership"),
        UniqueConstraint("tenant_id", "id", name="uq_membership_tenant_id"),
        UniqueConstraint("tenant_id", "id", "user_id", name="uq_membership_scope_id"),
        CheckConstraint("status IN ('invited','active','suspended','removed')", name="ck_membership_status"),
        Index("ix_membership_user", "user_id"),
        Index("ix_membership_tenant_status", "tenant_id", "status"),
        {"schema": "identity"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'invited'"))
    # Department is property-scoped, so it is validated in the service, not by an FK.
    department_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    job_title: Mapped[str | None] = mapped_column(String(120), nullable=True)
    joined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    invited_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True
    )
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Role(Base):
    """Tenant-local role."""

    __tablename__ = "role"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_role_code"),
        UniqueConstraint("tenant_id", "id", name="uq_role_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_role_status"),
        Index("ix_role_tenant", "tenant_id", "status"),
        Index("ix_role_code", "tenant_id", "code"),
        {"schema": "identity"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    code: Mapped[str] = mapped_column(String(60))
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_system: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Permission(Base):
    """Global permission catalog."""

    __tablename__ = "permission"
    __table_args__ = (
        Index("ix_permission_module", "module_code"),
        {"schema": "identity"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    code: Mapped[str] = mapped_column(String(120), unique=True)
    module_code: Mapped[str] = mapped_column(String(40))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RolePermission(Base):
    """Grant of a global permission to a tenant role."""

    __tablename__ = "role_permission"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "role_id"], ["identity.role.tenant_id", "identity.role.id"], name="fk_role_permission_role"
        ),
        UniqueConstraint("tenant_id", "role_id", "permission_id", name="uq_role_permission"),
        Index("ix_role_permission_role", "tenant_id", "role_id"),
        Index("ix_role_permission_permission", "tenant_id", "permission_id"),
        {"schema": "identity"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    permission_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.permission.id"))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TenantMembershipRole(Base):
    """Tenant-wide role assignment to a membership."""

    __tablename__ = "tenant_membership_role"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "membership_id"],
            ["identity.tenant_membership.tenant_id", "identity.tenant_membership.id"],
            name="fk_membership_role_membership",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "role_id"],
            ["identity.role.tenant_id", "identity.role.id"],
            name="fk_membership_role_role",
        ),
        UniqueConstraint("tenant_id", "membership_id", "role_id", name="uq_membership_role"),
        CheckConstraint("status IN ('active','inactive')", name="ck_membership_role_status"),
        CheckConstraint("status = 'inactive' OR revoked_at IS NULL", name="ck_membership_role_revocation"),
        Index("ix_membership_role_membership", "tenant_id", "membership_id"),
        Index("ix_membership_role_role", "tenant_id", "role_id"),
        {"schema": "identity"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    membership_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    assigned_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UserSession(Base):
    """Tenant-scoped server-side session (R-11). Stores hashed tokens only."""

    __tablename__ = "user_session"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "membership_id", "user_id"],
            ["identity.tenant_membership.tenant_id", "identity.tenant_membership.id", "identity.tenant_membership.user_id"],
            name="fk_user_session_membership",
        ),
        CheckConstraint("expires_at > created_at", name="ck_session_expiry"),
        Index("ix_session_membership", "tenant_id", "membership_id"),
        Index("ix_session_user", "tenant_id", "user_id"),
        Index("ix_session_expiry", "expires_at"),
        {"schema": "identity"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    membership_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    refresh_token_hash: Mapped[str] = mapped_column(String(255), unique=True)
    # Hashes of rotated tokens: presenting one again means the token was reused.
    refresh_token_history: Mapped[list] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    access_token_jti: Mapped[str | None] = mapped_column(String(80), unique=True, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TenantInvitation(Base):
    """One-time invitation to join a tenant."""

    __tablename__ = "tenant_invitation"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "initial_role_id"],
            ["identity.role.tenant_id", "identity.role.id"],
            name="fk_tenant_invitation_role",
        ),
        UniqueConstraint("token_hash", name="uq_invitation_token_hash"),
        CheckConstraint("status IN ('pending','accepted','expired','revoked')", name="ck_invitation_status"),
        CheckConstraint("expires_at > created_at", name="ck_invitation_expiry"),
        Index("ix_invitation_tenant_status", "tenant_id", "status", "created_at"),
        Index("ix_invitation_email", "email"),
        {"schema": "identity"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    email: Mapped[str] = mapped_column(String(255))
    initial_role_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    token_hash: Mapped[str] = mapped_column(String(255))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SensitiveActionApproval(Base):
    """Generic approval gate for sensitive actions (DB-03)."""

    __tablename__ = "sensitive_action_approval"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_approval_tenant_id"),
        CheckConstraint("status IN ('pending','approved','rejected','cancelled')", name="ck_approval_status"),
        CheckConstraint("decided_at IS NULL OR decided_at >= requested_at", name="ck_approval_dates"),
        Index("ix_approval_tenant_status", "tenant_id", "status", "requested_at"),
        Index("ix_approval_resource", "tenant_id", "resource_type", "resource_id"),
        {"schema": "identity"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    action_code: Mapped[str] = mapped_column(String(120))
    resource_type: Mapped[str] = mapped_column(String(80))
    resource_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    requested_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
