"""Laundry master data (R-21, R-22).

Revision ID: 0021_laundry_master
Revises: 0020_procurement_invoices
Create Date: 2026-12-17
"""
from alembic import op

revision = "0021_laundry_master"
down_revision = "0020_procurement_invoices"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS laundry")

    op.execute(
        """
        CREATE TABLE laundry.linen_condition (
            code varchar(30) PRIMARY KEY,
            name varchar(80) NOT NULL,
            is_terminal boolean NOT NULL,
            sort_order integer NOT NULL,
            CONSTRAINT ck_linen_condition_terminal CHECK ((code = 'discarded') = is_terminal)
        )
        """
    )
    op.execute(
        """
        INSERT INTO laundry.linen_condition (code, name, is_terminal, sort_order) VALUES
          ('clean', 'Clean', false, 1),
          ('used', 'Used', false, 2),
          ('soiled', 'Soiled', false, 3),
          ('damaged', 'Damaged', false, 4),
          ('missing', 'Missing', false, 5),
          ('discarded', 'Discarded', true, 6)
        """
    )

    op.execute(
        """
        CREATE TABLE laundry.linen_condition_transition (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            from_code varchar(30) NOT NULL REFERENCES laundry.linen_condition (code),
            to_code varchar(30) NOT NULL REFERENCES laundry.linen_condition (code),
            is_allowed boolean NOT NULL DEFAULT true,
            description text,
            CONSTRAINT uq_linen_condition_transition UNIQUE (from_code, to_code),
            CONSTRAINT ck_linen_transition_not_self CHECK (from_code <> to_code)
        )
        """
    )
    op.execute("CREATE INDEX ix_linen_transition_from ON laundry.linen_condition_transition (from_code, to_code)")
    op.execute(
        """
        INSERT INTO laundry.linen_condition_transition (from_code, to_code, is_allowed) VALUES
          ('clean', 'used', true),
          ('clean', 'damaged', true),
          ('used', 'soiled', true),
          ('used', 'damaged', true),
          ('used', 'missing', true),
          ('soiled', 'clean', true),
          ('soiled', 'damaged', true),
          ('soiled', 'missing', true),
          ('damaged', 'discarded', true),
          ('missing', 'clean', true)
        """
    )

    op.execute(
        """
        CREATE TABLE laundry.linen_type (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            inventory_item_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            size varchar(80),
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_linen_type_item FOREIGN KEY (tenant_id, inventory_item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT uq_linen_type_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_linen_type_tenant_id UNIQUE (tenant_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_linen_type_item ON laundry.linen_type (tenant_id, inventory_item_id)")
    op.execute("CREATE INDEX ix_linen_type_code ON laundry.linen_type (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE laundry.linen_batch (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            linen_type_id uuid NOT NULL,
            inventory_batch_id uuid,
            batch_number varchar(80) NOT NULL,
            condition_code varchar(30) NOT NULL REFERENCES laundry.linen_condition (code),
            quantity numeric(18,4) NOT NULL DEFAULT 0,
            received_at timestamptz,
            notes text,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_linen_batch_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_linen_batch_type FOREIGN KEY (tenant_id, linen_type_id) REFERENCES laundry.linen_type (tenant_id, id),
            CONSTRAINT fk_linen_batch_inventory FOREIGN KEY (tenant_id, property_id, inventory_batch_id) REFERENCES inventory.batch (tenant_id, property_id, id),
            CONSTRAINT uq_linen_batch_number UNIQUE (tenant_id, linen_type_id, batch_number),
            CONSTRAINT uq_linen_batch_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_linen_batch_quantity CHECK (quantity >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_linen_batch_type ON laundry.linen_batch (tenant_id, linen_type_id)")
    op.execute("CREATE INDEX ix_linen_batch_condition ON laundry.linen_batch (tenant_id, condition_code)")
    op.execute("CREATE INDEX ix_linen_batch_property ON laundry.linen_batch (tenant_id, property_id)")

    op.execute(
        """
        CREATE TABLE laundry.provider (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(40) NOT NULL,
            name varchar(200) NOT NULL,
            supplier_id uuid,
            contact jsonb,
            turnaround_days integer,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_provider_supplier FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id),
            CONSTRAINT uq_provider_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_provider_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_provider_turnaround CHECK (turnaround_days IS NULL OR turnaround_days >= 0),
            CONSTRAINT ck_provider_status CHECK (status IN ('active', 'inactive', 'blocked'))
        )
        """
    )
    op.execute("CREATE INDEX ix_provider_supplier ON laundry.provider (tenant_id, supplier_id)")
    op.execute("CREATE INDEX ix_provider_code ON laundry.provider (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE laundry.provider_price (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            provider_id uuid NOT NULL,
            linen_type_id uuid NOT NULL,
            unit_price numeric(18,4) NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_provider_price_provider FOREIGN KEY (tenant_id, provider_id) REFERENCES laundry.provider (tenant_id, id),
            CONSTRAINT fk_provider_price_type FOREIGN KEY (tenant_id, linen_type_id) REFERENCES laundry.linen_type (tenant_id, id),
            CONSTRAINT uq_provider_price UNIQUE (tenant_id, provider_id, linen_type_id, effective_from),
            CONSTRAINT ck_provider_price_amount CHECK (unit_price >= 0),
            CONSTRAINT ck_provider_price_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_provider_price_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_provider_price_provider ON laundry.provider_price (tenant_id, provider_id)")
    op.execute("CREATE INDEX ix_provider_price_effective ON laundry.provider_price (tenant_id, effective_from, effective_to)")

    for table in ("linen_type", "linen_batch", "provider", "provider_price"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON laundry.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )
        op.execute(f"ALTER TABLE laundry.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE laundry.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON laundry.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in ("provider_price", "provider", "linen_batch", "linen_type", "linen_condition_transition", "linen_condition"):
        op.execute(f"DROP TABLE IF EXISTS laundry.{table}")
    op.execute("DROP SCHEMA IF EXISTS laundry")
