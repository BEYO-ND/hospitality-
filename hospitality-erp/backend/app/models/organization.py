"""Organization and property models (DB-02)."""
import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Organization(Base):
    __tablename__ = "organization"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "parent_organization_id"],
            ["organization.organization.tenant_id", "organization.organization.id"],
            name="fk_organization_parent",
        ),
        UniqueConstraint("tenant_id", "code", name="uq_organization_code"),
        UniqueConstraint("tenant_id", "id", name="uq_organization_tenant_id"),
        CheckConstraint("parent_organization_id <> id", name="ck_organization_no_self_parent"),
        CheckConstraint("organization_type IN ('group','company','operating')", name="ck_organization_type"),
        Index("ix_organization_parent", "tenant_id", "parent_organization_id"),
        Index("ix_organization_code", "tenant_id", "code"),
        {"schema": "organization"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    parent_organization_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    organization_type: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))


class OrganizationSetting(Base):
    __tablename__ = "organization_setting"
    __table_args__ = (
        UniqueConstraint("tenant_id", "organization_id", "key", name="uq_organization_setting"),
        Index("ix_organization_setting_org", "tenant_id", "organization_id"),
        {"schema": "organization"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    key: Mapped[str] = mapped_column(String(100))
    value: Mapped[dict] = mapped_column(JSONB)


class LegalEntity(Base):
    __tablename__ = "legal_entity"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_legal_entity_code"),
        UniqueConstraint("tenant_id", "registration_number", name="uq_legal_entity_registration"),
        UniqueConstraint("tenant_id", "id", name="uq_legal_entity_tenant_id"),
        CheckConstraint("status IN ('active','inactive')", name="ck_legal_entity_status"),
        Index("ix_legal_entity_org", "tenant_id", "organization_id"),
        {"schema": "organization"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    legal_name: Mapped[str] = mapped_column(String(200))
    registration_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    tax_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    address: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))


class BusinessRegistration(Base):
    __tablename__ = "business_registration"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "legal_entity_id", "registration_type", "registration_number", name="uq_registration"
        ),
        CheckConstraint("expires_at IS NULL OR issued_at IS NULL OR expires_at >= issued_at", name="ck_registration_dates"),
        Index("ix_registration_entity", "tenant_id", "legal_entity_id"),
        Index("ix_registration_expiry", "tenant_id", "expires_at"),
        {"schema": "organization"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    registration_type: Mapped[str] = mapped_column(String(40))
    registration_number: Mapped[str] = mapped_column(String(80))
    issuing_authority: Mapped[str | None] = mapped_column(String(160), nullable=True)
    issued_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    expires_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    document_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Property(Base):
    __tablename__ = "property"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_property_code"),
        UniqueConstraint("tenant_id", "id", name="uq_property_tenant_id"),
        CheckConstraint("property_type IN ('hotel','villa','resort','boutique','other')", name="ck_property_type"),
        CheckConstraint("status IN ('planning','active','inactive')", name="ck_property_status"),
        Index("ix_property_org", "tenant_id", "organization_id"),
        Index("ix_property_code", "tenant_id", "code"),
        {"schema": "property"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(160))
    property_type: Mapped[str] = mapped_column(String(30))
    timezone: Mapped[str] = mapped_column(String(80), server_default=text("'UTC'"))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'planning'"))
    address: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("identity.user.id"))


class PropertyLegalEntity(Base):
    __tablename__ = "property_legal_entity"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "legal_entity_id", "effective_from", name="uq_property_legal_active"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_property_legal_dates"),
        Index("ix_property_legal_property", "tenant_id", "property_id"),
        Index("ix_property_legal_entity", "tenant_id", "legal_entity_id"),
        {"schema": "property"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    legal_entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    relationship_type: Mapped[str] = mapped_column(String(30))
    is_primary: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    effective_from: Mapped[date] = mapped_column(Date)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Department(Base):
    __tablename__ = "department"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "property_id", "parent_department_id"],
            ["property.department.tenant_id", "property.department.property_id", "property.department.id"],
            name="fk_department_parent",
        ),
        UniqueConstraint("tenant_id", "property_id", "code", name="uq_department_code"),
        UniqueConstraint("tenant_id", "property_id", "id", name="uq_department_scope_id"),
        CheckConstraint("parent_department_id <> id", name="ck_department_no_self_parent"),
        Index("ix_department_property", "tenant_id", "property_id"),
        Index("ix_department_parent", "tenant_id", "property_id", "parent_department_id"),
        {"schema": "property"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    parent_department_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(120))
    department_type: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PropertySetting(Base):
    __tablename__ = "property_setting"
    __table_args__ = (
        UniqueConstraint("tenant_id", "property_id", "key", name="uq_property_setting"),
        Index("ix_property_setting_property", "tenant_id", "property_id"),
        {"schema": "property"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("tenancy.tenant.id"))
    property_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    key: Mapped[str] = mapped_column(String(100))
    value: Mapped[dict] = mapped_column(JSONB)
