"""Inventory master data.

Revision ID: 0016_inventory_master
Revises: 0015_meal_packages
Create Date: 2026-12-17
"""
from alembic import op

revision = "0016_inventory_master"
down_revision = "0015_meal_packages"
branch_labels = None
depends_on = None

ZERO = "'00000000-0000-0000-0000-000000000000'::uuid"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS inventory")

    op.execute(
        """
        CREATE TABLE inventory.category (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            parent_category_id uuid,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_category_parent FOREIGN KEY (tenant_id, parent_category_id) REFERENCES inventory.category (tenant_id, id),
            CONSTRAINT uq_category_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_category_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_category_no_self_parent CHECK (parent_category_id <> id),
            CONSTRAINT ck_category_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_category_parent ON inventory.category (tenant_id, parent_category_id)")
    op.execute("CREATE INDEX ix_category_code ON inventory.category (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE inventory.uom (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(20) NOT NULL,
            name varchar(120) NOT NULL,
            dimension varchar(30) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_uom_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_uom_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_uom_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_uom_code ON inventory.uom (tenant_id, code)")
    op.execute("CREATE INDEX ix_uom_dimension ON inventory.uom (tenant_id, dimension)")

    op.execute(
        """
        CREATE TABLE inventory.uom_conversion (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            from_uom_id uuid NOT NULL,
            to_uom_id uuid NOT NULL,
            factor numeric(18,6) NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_uom_conversion_from FOREIGN KEY (tenant_id, from_uom_id) REFERENCES inventory.uom (tenant_id, id),
            CONSTRAINT fk_uom_conversion_to FOREIGN KEY (tenant_id, to_uom_id) REFERENCES inventory.uom (tenant_id, id),
            CONSTRAINT uq_uom_conversion UNIQUE (tenant_id, from_uom_id, to_uom_id, effective_from),
            CONSTRAINT ck_uom_conversion CHECK (from_uom_id <> to_uom_id AND factor > 0),
            CONSTRAINT ck_uom_conversion_dates CHECK (effective_to IS NULL OR effective_to >= effective_from)
        )
        """
    )
    op.execute("CREATE INDEX ix_uom_conversion_from ON inventory.uom_conversion (tenant_id, from_uom_id)")
    op.execute("CREATE INDEX ix_uom_conversion_to ON inventory.uom_conversion (tenant_id, to_uom_id)")

    op.execute(
        """
        CREATE TABLE inventory.item (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid,
            category_id uuid NOT NULL,
            base_uom_id uuid NOT NULL,
            code varchar(60) NOT NULL,
            name varchar(160) NOT NULL,
            description text,
            valuation_method varchar(30) NOT NULL DEFAULT 'weighted_average',
            is_stock_tracked boolean NOT NULL DEFAULT true,
            is_batch_tracked boolean NOT NULL DEFAULT false,
            is_expiry_tracked boolean NOT NULL DEFAULT false,
            reorder_level numeric(18,4),
            standard_cost numeric(18,4),
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_item_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_item_category FOREIGN KEY (tenant_id, category_id) REFERENCES inventory.category (tenant_id, id),
            CONSTRAINT fk_item_uom FOREIGN KEY (tenant_id, base_uom_id) REFERENCES inventory.uom (tenant_id, id),
            CONSTRAINT uq_item_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_item_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_item_valuation_method CHECK (valuation_method IN ('weighted_average', 'fifo')),
            CONSTRAINT ck_item_tracking CHECK (is_expiry_tracked = false OR is_batch_tracked = true),
            CONSTRAINT ck_item_costs CHECK (standard_cost IS NULL OR standard_cost >= 0)
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_item_code ON inventory.item (tenant_id, COALESCE(property_id, {ZERO}), code)"
    )
    op.execute("CREATE INDEX ix_item_category ON inventory.item (tenant_id, category_id)")
    op.execute("CREATE INDEX ix_item_property ON inventory.item (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_item_code ON inventory.item (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE inventory.warehouse (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL REFERENCES property.property (id),
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            warehouse_type varchar(30) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_warehouse_code UNIQUE (tenant_id, property_id, code),
            CONSTRAINT uq_warehouse_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_warehouse_scope_id UNIQUE (tenant_id, property_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_warehouse_property ON inventory.warehouse (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_warehouse_code ON inventory.warehouse (tenant_id, property_id, code)")

    op.execute(
        """
        CREATE TABLE inventory.location (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            warehouse_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(120),
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_location_warehouse FOREIGN KEY (tenant_id, property_id, warehouse_id) REFERENCES inventory.warehouse (tenant_id, property_id, id),
            CONSTRAINT uq_location_code UNIQUE (tenant_id, warehouse_id, code),
            CONSTRAINT uq_location_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_location_scope_id UNIQUE (tenant_id, property_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_location_warehouse ON inventory.location (tenant_id, warehouse_id)")
    op.execute("CREATE INDEX ix_location_code ON inventory.location (tenant_id, warehouse_id, code)")

    op.execute(
        """
        CREATE TABLE inventory.batch (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            item_id uuid NOT NULL,
            batch_number varchar(80) NOT NULL,
            received_at timestamptz,
            expiry_date date,
            supplier_id uuid,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_batch_item FOREIGN KEY (tenant_id, item_id) REFERENCES inventory.item (tenant_id, id),
            -- supplier_id -> procurement.supplier is added with the procurement schema.
            CONSTRAINT uq_batch_number UNIQUE (tenant_id, item_id, batch_number),
            CONSTRAINT uq_batch_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_batch_scope_id UNIQUE (tenant_id, property_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_batch_item ON inventory.batch (tenant_id, item_id)")
    op.execute("CREATE INDEX ix_batch_expiry ON inventory.batch (tenant_id, expiry_date)")
    op.execute("CREATE INDEX ix_batch_supplier ON inventory.batch (tenant_id, supplier_id)")

    for table in ("category", "uom", "uom_conversion", "item", "warehouse", "location", "batch"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON inventory.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )
        op.execute(f"ALTER TABLE inventory.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE inventory.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON inventory.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in ("batch", "location", "warehouse", "item", "uom_conversion", "uom", "category"):
        op.execute(f"DROP TABLE IF EXISTS inventory.{table}")
    op.execute("DROP SCHEMA IF EXISTS inventory")
