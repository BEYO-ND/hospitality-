"""Platform catalog.

Revision ID: 0007_platform_catalog
Revises: 0006_organization_property
Create Date: 2026-12-17
"""
from alembic import op

revision = "0007_platform_catalog"
down_revision = "0006_organization_property"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS platform")

    op.execute(
        """
        CREATE TABLE platform.plan (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            description text,
            billing_interval varchar(20) NOT NULL,
            is_active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_plan_code UNIQUE (code),
            CONSTRAINT ck_plan_billing_interval CHECK (billing_interval IN ('monthly', 'annual'))
        )
        """
    )
    op.execute("CREATE INDEX ix_plan_is_active ON platform.plan (is_active)")

    op.execute(
        """
        CREATE TABLE platform.module (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            description text,
            is_core boolean NOT NULL DEFAULT false,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_module_code UNIQUE (code)
        )
        """
    )

    op.execute(
        """
        CREATE TABLE platform.plan_module (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            plan_id uuid NOT NULL REFERENCES platform.plan (id),
            module_id uuid NOT NULL REFERENCES platform.module (id),
            is_included boolean NOT NULL DEFAULT true,
            sort_order integer NOT NULL DEFAULT 0,
            CONSTRAINT uq_plan_module UNIQUE (plan_id, module_id)
        )
        """
    )
    op.execute("CREATE INDEX ix_plan_module_module ON platform.plan_module (module_id)")

    op.execute(
        """
        CREATE TABLE platform.platform_admin (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id uuid NOT NULL REFERENCES identity."user" (id),
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            CONSTRAINT uq_platform_admin_user UNIQUE (user_id),
            CONSTRAINT ck_platform_admin_status CHECK (status IN ('active', 'suspended'))
        )
        """
    )

    op.execute(
        """
        CREATE TABLE platform.platform_setting (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            key varchar(100) NOT NULL,
            value jsonb NOT NULL,
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_platform_setting_key UNIQUE (key)
        )
        """
    )

    op.execute(
        """
        CREATE TABLE platform.usage_metric (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            code varchar(60) NOT NULL,
            name varchar(120) NOT NULL,
            event_type varchar(120) NOT NULL,
            unit varchar(40) NOT NULL,
            is_billable boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_usage_metric_code UNIQUE (code)
        )
        """
    )
    op.execute("CREATE INDEX ix_usage_metric_event_type ON platform.usage_metric (event_type)")

    for table in ("plan", "module"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON platform.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    # The deferred FK identity.permission.module_code -> platform.module.code is not added yet:
    # the blueprint does not fix whether platform.module.code holds the module letters A-N or the
    # permission prefixes (e.g. 'pms'), so the taxonomy must be decided first (R-23).


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS platform.usage_metric")
    op.execute("DROP TABLE IF EXISTS platform.platform_setting")
    op.execute("DROP TABLE IF EXISTS platform.platform_admin")
    op.execute("DROP TABLE IF EXISTS platform.plan_module")
    op.execute("DROP TABLE IF EXISTS platform.module")
    op.execute("DROP TABLE IF EXISTS platform.plan")
    op.execute("DROP SCHEMA IF EXISTS platform")
