"""Tenant subscriptions, property/module fees and change history.

Revision ID: 0008_subscription
Revises: 0007_platform_catalog
Create Date: 2026-12-17
"""
from alembic import op

revision = "0008_subscription"
down_revision = "0007_platform_catalog"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE tenancy.subscription (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            plan_id uuid NOT NULL REFERENCES platform.plan (id),
            status varchar(20) NOT NULL DEFAULT 'trial',
            billing_interval varchar(20) NOT NULL,
            base_amount numeric(18,4) NOT NULL,
            currency_code char(3) NOT NULL,
            start_date date NOT NULL,
            end_date date,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            CONSTRAINT uq_subscription_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_subscription_dates CHECK (end_date IS NULL OR end_date >= start_date),
            CONSTRAINT ck_subscription_status CHECK (status IN ('trial', 'active', 'suspended', 'cancelled', 'expired'))
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_subscription_active ON tenancy.subscription (tenant_id) "
        "WHERE status IN ('trial', 'active')"
    )
    op.execute("CREATE INDEX ix_subscription_plan ON tenancy.subscription (plan_id)")

    op.execute(
        """
        CREATE TABLE tenancy.subscription_property_fee (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            subscription_id uuid NOT NULL,
            property_id uuid NOT NULL,
            amount numeric(18,4) NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_property_fee_subscription FOREIGN KEY (tenant_id, subscription_id)
                REFERENCES tenancy.subscription (tenant_id, id),
            CONSTRAINT fk_property_fee_property FOREIGN KEY (tenant_id, property_id)
                REFERENCES property.property (tenant_id, id),
            CONSTRAINT uq_property_fee_active UNIQUE (tenant_id, subscription_id, property_id, effective_from),
            CONSTRAINT ck_property_fee_dates CHECK (effective_to IS NULL OR effective_to >= effective_from)
        )
        """
    )
    op.execute("CREATE INDEX ix_property_fee_subscription ON tenancy.subscription_property_fee (tenant_id, subscription_id)")
    op.execute("CREATE INDEX ix_property_fee_property ON tenancy.subscription_property_fee (tenant_id, property_id)")

    op.execute(
        """
        CREATE TABLE tenancy.subscription_module (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            subscription_id uuid NOT NULL,
            module_id uuid NOT NULL REFERENCES platform.module (id),
            is_enabled boolean NOT NULL DEFAULT true,
            enabled_at timestamptz,
            disabled_at timestamptz,
            fee_amount numeric(18,4),
            CONSTRAINT fk_subscription_module_subscription FOREIGN KEY (tenant_id, subscription_id)
                REFERENCES tenancy.subscription (tenant_id, id),
            CONSTRAINT uq_subscription_module UNIQUE (tenant_id, subscription_id, module_id),
            CONSTRAINT ck_module_dates CHECK (disabled_at IS NULL OR enabled_at IS NULL OR disabled_at >= enabled_at)
        )
        """
    )
    op.execute("CREATE INDEX ix_subscription_module_subscription ON tenancy.subscription_module (tenant_id, subscription_id)")

    op.execute(
        """
        CREATE TABLE tenancy.subscription_change (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            subscription_id uuid NOT NULL,
            change_type varchar(40) NOT NULL,
            from_value jsonb,
            to_value jsonb NOT NULL,
            effective_at timestamptz NOT NULL,
            approved_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_subscription_change_subscription FOREIGN KEY (tenant_id, subscription_id)
                REFERENCES tenancy.subscription (tenant_id, id),
            CONSTRAINT ck_subscription_change_type CHECK (
                change_type IN ('plan_change', 'module_toggle', 'property_add', 'property_remove', 'status_change')
            )
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_subscription_change_subscription ON tenancy.subscription_change (tenant_id, subscription_id, effective_at)"
    )

    for table in ("subscription", "subscription_property_fee"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON tenancy.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in ("subscription", "subscription_property_fee", "subscription_module", "subscription_change"):
        op.execute(f"ALTER TABLE tenancy.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE tenancy.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON tenancy.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in ("subscription_change", "subscription_module", "subscription_property_fee", "subscription"):
        op.execute(f"DROP TABLE IF EXISTS tenancy.{table}")
