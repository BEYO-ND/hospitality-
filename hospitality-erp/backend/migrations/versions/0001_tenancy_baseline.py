"""Tenancy baseline: tenant root and tenant settings with RLS.

Revision ID: 0001_tenancy
Revises:
Create Date: 2026-12-17
"""
from alembic import op

revision = "0001_tenancy"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS tenancy")

    op.execute(
        """
        CREATE TABLE tenancy.tenant (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            region_code varchar(40) NOT NULL,
            currency_code char(3) NOT NULL,
            timezone varchar(80) NOT NULL DEFAULT 'UTC',
            status varchar(20) NOT NULL DEFAULT 'trial',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            created_by uuid,
            CONSTRAINT uq_tenant_code UNIQUE (code),
            CONSTRAINT ck_tenant_status CHECK (status IN ('trial', 'active', 'suspended', 'cancelled')),
            CONSTRAINT ck_tenant_currency_code CHECK (currency_code ~ '^[A-Z]{3}$')
        )
        """
    )
    op.execute("CREATE INDEX ix_tenant_region ON tenancy.tenant (region_code)")

    op.execute(
        """
        CREATE TABLE tenancy.tenant_setting (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            key varchar(100) NOT NULL,
            value jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_tenant_setting UNIQUE (tenant_id, key)
        )
        """
    )
    op.execute("CREATE INDEX ix_tenant_setting_tenant ON tenancy.tenant_setting (tenant_id)")

    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.set_updated_at()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END
        $$
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_tenant_updated_at
        BEFORE UPDATE ON tenancy.tenant
        FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_tenant_setting_updated_at
        BEFORE UPDATE ON tenancy.tenant_setting
        FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
        """
    )

    # DB-00 section 4: tenant-owned table protected by RLS.
    op.execute("ALTER TABLE tenancy.tenant_setting ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE tenancy.tenant_setting FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON tenancy.tenant_setting
          USING (tenant_id = current_setting('app.tenant_id')::uuid)
          WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS tenancy.tenant_setting")
    op.execute("DROP TABLE IF EXISTS tenancy.tenant")
    op.execute("DROP FUNCTION IF EXISTS public.set_updated_at() CASCADE")
    op.execute("DROP SCHEMA IF EXISTS tenancy")
