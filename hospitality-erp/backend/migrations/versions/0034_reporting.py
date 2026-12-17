"""Reporting read models.

Revision ID: 0034_reporting
Revises: 0033_notifications_audit
Create Date: 2026-12-17
"""
from alembic import op

revision = "0034_reporting"
down_revision = "0033_notifications_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS reporting")

    op.execute(
        """
        CREATE TABLE reporting.occupancy_daily (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            stay_date date NOT NULL,
            rooms_occupied integer NOT NULL DEFAULT 0,
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_occupancy_daily UNIQUE (tenant_id, property_id, stay_date)
        )
        """
    )
    op.execute("CREATE INDEX ix_occupancy_daily_tenant_date ON reporting.occupancy_daily (tenant_id, stay_date)")

    op.execute(
        """
        CREATE TABLE reporting.revenue_daily (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            business_date date NOT NULL,
            line_type varchar(30) NOT NULL,
            amount numeric(18,4) NOT NULL DEFAULT 0,
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_revenue_daily UNIQUE (tenant_id, property_id, business_date, line_type)
        )
        """
    )
    op.execute("CREATE INDEX ix_revenue_daily_tenant_date ON reporting.revenue_daily (tenant_id, business_date)")

    op.execute(
        """
        CREATE TABLE reporting.stock_value (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            item_id uuid NOT NULL,
            warehouse_id uuid NOT NULL,
            quantity numeric(18,4) NOT NULL DEFAULT 0,
            value_amount numeric(18,4) NOT NULL DEFAULT 0,
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_stock_value UNIQUE (tenant_id, item_id, warehouse_id)
        )
        """
    )
    op.execute("CREATE INDEX ix_stock_value_tenant_item ON reporting.stock_value (tenant_id, item_id)")

    op.execute(
        """
        CREATE TABLE reporting.projection_checkpoint (
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            consumer_name varchar(80) NOT NULL,
            last_event_id uuid,
            last_occurred_at timestamptz,
            processed_count integer NOT NULL DEFAULT 0,
            updated_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (tenant_id, consumer_name)
        )
        """
    )

    for table in ("occupancy_daily", "revenue_daily", "stock_value", "projection_checkpoint"):
        op.execute(f"ALTER TABLE reporting.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE reporting.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON reporting.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in ("projection_checkpoint", "stock_value", "revenue_daily", "occupancy_daily"):
        op.execute(f"DROP TABLE IF EXISTS reporting.{table}")
    op.execute("DROP SCHEMA IF EXISTS reporting")
