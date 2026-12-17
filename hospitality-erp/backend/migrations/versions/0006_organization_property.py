"""Organization and property structure.

Revision ID: 0006_organization_property
Revises: 0005_tenant_invitation
Create Date: 2026-12-17
"""
from alembic import op

revision = "0006_organization_property"
down_revision = "0005_tenant_invitation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS organization")
    op.execute("CREATE SCHEMA IF NOT EXISTS property")

    op.execute(
        """
        CREATE TABLE organization.organization (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            parent_organization_id uuid,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            organization_type varchar(30) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            CONSTRAINT fk_organization_parent FOREIGN KEY (tenant_id, parent_organization_id)
                REFERENCES organization.organization (tenant_id, id),
            CONSTRAINT uq_organization_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_organization_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_organization_no_self_parent CHECK (parent_organization_id <> id),
            CONSTRAINT ck_organization_type CHECK (organization_type IN ('group', 'company', 'operating'))
        )
        """
    )
    op.execute("CREATE INDEX ix_organization_parent ON organization.organization (tenant_id, parent_organization_id)")
    op.execute("CREATE INDEX ix_organization_code ON organization.organization (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE organization.organization_setting (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            organization_id uuid NOT NULL,
            key varchar(100) NOT NULL,
            value jsonb NOT NULL,
            CONSTRAINT fk_organization_setting_org FOREIGN KEY (tenant_id, organization_id)
                REFERENCES organization.organization (tenant_id, id),
            CONSTRAINT uq_organization_setting UNIQUE (tenant_id, organization_id, key)
        )
        """
    )
    op.execute("CREATE INDEX ix_organization_setting_org ON organization.organization_setting (tenant_id, organization_id)")

    op.execute(
        """
        CREATE TABLE organization.legal_entity (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            organization_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            legal_name varchar(200) NOT NULL,
            registration_number varchar(80),
            tax_id varchar(80),
            status varchar(20) NOT NULL DEFAULT 'active',
            address jsonb,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            CONSTRAINT fk_legal_entity_org FOREIGN KEY (tenant_id, organization_id)
                REFERENCES organization.organization (tenant_id, id),
            CONSTRAINT uq_legal_entity_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_legal_entity_registration UNIQUE (tenant_id, registration_number),
            CONSTRAINT uq_legal_entity_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_legal_entity_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_legal_entity_org ON organization.legal_entity (tenant_id, organization_id)")

    op.execute(
        """
        CREATE TABLE organization.business_registration (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            legal_entity_id uuid NOT NULL,
            registration_type varchar(40) NOT NULL,
            registration_number varchar(80) NOT NULL,
            issuing_authority varchar(160),
            issued_at date,
            expires_at date,
            document_reference varchar(255),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_registration_entity FOREIGN KEY (tenant_id, legal_entity_id)
                REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT uq_registration UNIQUE (tenant_id, legal_entity_id, registration_type, registration_number),
            CONSTRAINT ck_registration_dates CHECK (expires_at IS NULL OR issued_at IS NULL OR expires_at >= issued_at)
        )
        """
    )
    op.execute("CREATE INDEX ix_registration_entity ON organization.business_registration (tenant_id, legal_entity_id)")
    op.execute("CREATE INDEX ix_registration_expiry ON organization.business_registration (tenant_id, expires_at)")

    op.execute(
        """
        CREATE TABLE property.property (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            organization_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            property_type varchar(30) NOT NULL,
            timezone varchar(80) NOT NULL DEFAULT 'UTC',
            status varchar(20) NOT NULL DEFAULT 'planning',
            address jsonb,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            CONSTRAINT fk_property_org FOREIGN KEY (tenant_id, organization_id)
                REFERENCES organization.organization (tenant_id, id),
            CONSTRAINT uq_property_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_property_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_property_type CHECK (property_type IN ('hotel', 'villa', 'resort', 'boutique', 'other')),
            CONSTRAINT ck_property_status CHECK (status IN ('planning', 'active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_property_org ON property.property (tenant_id, organization_id)")
    op.execute("CREATE INDEX ix_property_code ON property.property (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE property.property_legal_entity (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            legal_entity_id uuid NOT NULL,
            relationship_type varchar(30) NOT NULL,
            is_primary boolean NOT NULL DEFAULT false,
            effective_from date NOT NULL,
            effective_to date,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_property_legal_property FOREIGN KEY (tenant_id, property_id)
                REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_property_legal_entity FOREIGN KEY (tenant_id, legal_entity_id)
                REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT uq_property_legal_active UNIQUE (tenant_id, property_id, legal_entity_id, effective_from),
            CONSTRAINT ck_property_legal_dates CHECK (effective_to IS NULL OR effective_to >= effective_from)
        )
        """
    )
    op.execute("CREATE INDEX ix_property_legal_property ON property.property_legal_entity (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_property_legal_entity ON property.property_legal_entity (tenant_id, legal_entity_id)")
    op.execute(
        "CREATE UNIQUE INDEX uq_property_legal_primary ON property.property_legal_entity (tenant_id, property_id) "
        "WHERE is_primary = true AND effective_to IS NULL"
    )

    op.execute(
        """
        CREATE TABLE property.department (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            parent_department_id uuid,
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            department_type varchar(40) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_department_property FOREIGN KEY (tenant_id, property_id)
                REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_department_parent FOREIGN KEY (tenant_id, property_id, parent_department_id)
                REFERENCES property.department (tenant_id, property_id, id),
            CONSTRAINT uq_department_code UNIQUE (tenant_id, property_id, code),
            CONSTRAINT uq_department_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_department_no_self_parent CHECK (parent_department_id <> id)
        )
        """
    )
    op.execute("CREATE INDEX ix_department_property ON property.department (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_department_parent ON property.department (tenant_id, property_id, parent_department_id)")

    op.execute(
        """
        CREATE TABLE property.property_setting (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            key varchar(100) NOT NULL,
            value jsonb NOT NULL,
            CONSTRAINT fk_property_setting_property FOREIGN KEY (tenant_id, property_id)
                REFERENCES property.property (tenant_id, id),
            CONSTRAINT uq_property_setting UNIQUE (tenant_id, property_id, key)
        )
        """
    )
    op.execute("CREATE INDEX ix_property_setting_property ON property.property_setting (tenant_id, property_id)")

    tables = [
        ("organization", "organization"),
        ("organization", "legal_entity"),
        ("organization", "business_registration"),
        ("property", "property"),
        ("property", "property_legal_entity"),
        ("property", "department"),
    ]
    for schema, table in tables:
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON {schema}.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for schema, table in [
        ("organization", "organization"),
        ("organization", "organization_setting"),
        ("organization", "legal_entity"),
        ("organization", "business_registration"),
        ("property", "property"),
        ("property", "property_legal_entity"),
        ("property", "department"),
        ("property", "property_setting"),
    ]:
        op.execute(f"ALTER TABLE {schema}.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {schema}.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON {schema}.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for schema, table in [
        ("property", "property_setting"),
        ("property", "department"),
        ("property", "property_legal_entity"),
        ("property", "property"),
        ("organization", "business_registration"),
        ("organization", "legal_entity"),
        ("organization", "organization_setting"),
        ("organization", "organization"),
    ]:
        op.execute(f"DROP TABLE IF EXISTS {schema}.{table}")
    op.execute("DROP SCHEMA IF EXISTS property")
    op.execute("DROP SCHEMA IF EXISTS organization")
