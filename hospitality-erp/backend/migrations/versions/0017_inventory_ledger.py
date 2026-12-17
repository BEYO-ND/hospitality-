"""Inventory ledger: movements, balances, cost layers, counts, reorder rules.

Revision ID: 0017_inventory_ledger
Revises: 0016_inventory_master
Create Date: 2026-12-17
"""
from alembic import op

revision = "0017_inventory_ledger"
down_revision = "0016_inventory_master"
branch_labels = None
depends_on = None

ZERO = "'00000000-0000-0000-0000-000000000000'::uuid"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE inventory.stock_movement (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            idempotency_key varchar(120) NOT NULL,
            movement_type varchar(30) NOT NULL,
            source_module varchar(40) NOT NULL,
            source_id uuid,
            source_event_id uuid,
            item_id uuid NOT NULL,
            warehouse_id uuid NOT NULL,
            location_id uuid,
            batch_id uuid,
            uom_id uuid NOT NULL,
            quantity numeric(18,4) NOT NULL,
            unit_cost numeric(18,4) NOT NULL,
            total_cost numeric(18,4) NOT NULL,
            transfer_group_id uuid,
            reversal_of_movement_id uuid,
            movement_date date NOT NULL,
            posted_at timestamptz NOT NULL,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_movement_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_movement_item FOREIGN KEY (tenant_id, item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT fk_movement_warehouse FOREIGN KEY (tenant_id, property_id, warehouse_id) REFERENCES inventory.warehouse (tenant_id, property_id, id),
            CONSTRAINT fk_movement_location FOREIGN KEY (tenant_id, property_id, location_id) REFERENCES inventory.location (tenant_id, property_id, id),
            CONSTRAINT fk_movement_batch FOREIGN KEY (tenant_id, property_id, batch_id) REFERENCES inventory.batch (tenant_id, property_id, id),
            CONSTRAINT fk_movement_uom FOREIGN KEY (tenant_id, uom_id) REFERENCES inventory.uom (tenant_id, id),
            CONSTRAINT fk_movement_reversal FOREIGN KEY (tenant_id, reversal_of_movement_id) REFERENCES inventory.stock_movement (tenant_id, id),
            CONSTRAINT uq_stock_movement_idempotency UNIQUE (tenant_id, source_module, idempotency_key),
            CONSTRAINT uq_stock_movement_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_stock_movement_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_movement_quantity CHECK (quantity <> 0),
            CONSTRAINT ck_movement_cost CHECK (unit_cost >= 0),
            CONSTRAINT ck_movement_balance_effect CHECK (
                (movement_type IN ('receipt', 'transfer_in') AND quantity > 0)
                OR (movement_type IN ('issue', 'transfer_out', 'consumption') AND quantity < 0)
                OR movement_type IN ('adjustment', 'count_adjustment', 'reversal')
            ),
            CONSTRAINT ck_movement_no_self_reversal CHECK (reversal_of_movement_id <> id)
        )
        """
    )
    op.execute("CREATE INDEX ix_movement_item_date ON inventory.stock_movement (tenant_id, item_id, movement_date)")
    op.execute("CREATE INDEX ix_movement_warehouse_date ON inventory.stock_movement (tenant_id, warehouse_id, movement_date)")
    op.execute("CREATE INDEX ix_movement_batch ON inventory.stock_movement (tenant_id, batch_id)")
    op.execute("CREATE INDEX ix_movement_source ON inventory.stock_movement (tenant_id, source_module, source_id)")
    op.execute("CREATE INDEX ix_movement_transfer ON inventory.stock_movement (tenant_id, transfer_group_id)")

    op.execute(
        """
        CREATE TABLE inventory.stock_balance (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            item_id uuid NOT NULL,
            warehouse_id uuid NOT NULL,
            location_id uuid,
            batch_id uuid,
            quantity numeric(18,4) NOT NULL DEFAULT 0,
            average_cost numeric(18,4) NOT NULL DEFAULT 0,
            last_movement_id uuid,
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_balance_item FOREIGN KEY (tenant_id, item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT fk_balance_warehouse FOREIGN KEY (tenant_id, warehouse_id) REFERENCES inventory.warehouse (tenant_id, id),
            CONSTRAINT fk_balance_location FOREIGN KEY (tenant_id, location_id) REFERENCES inventory.location (tenant_id, id),
            CONSTRAINT fk_balance_batch FOREIGN KEY (tenant_id, batch_id) REFERENCES inventory.batch (tenant_id, id),
            CONSTRAINT fk_balance_last_movement FOREIGN KEY (tenant_id, last_movement_id) REFERENCES inventory.stock_movement (tenant_id, id),
            CONSTRAINT ck_balance_cost CHECK (average_cost >= 0)
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_stock_balance ON inventory.stock_balance (tenant_id, item_id, warehouse_id, COALESCE(location_id, {ZERO}), COALESCE(batch_id, {ZERO}))"
    )
    op.execute("CREATE INDEX ix_balance_item ON inventory.stock_balance (tenant_id, item_id)")
    op.execute("CREATE INDEX ix_balance_warehouse ON inventory.stock_balance (tenant_id, warehouse_id)")
    op.execute("CREATE INDEX ix_balance_batch ON inventory.stock_balance (tenant_id, batch_id)")

    op.execute(
        """
        CREATE TABLE inventory.cost_layer (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            item_id uuid NOT NULL,
            warehouse_id uuid NOT NULL,
            batch_id uuid,
            receipt_movement_id uuid NOT NULL,
            quantity_opening numeric(18,4) NOT NULL,
            quantity_remaining numeric(18,4) NOT NULL,
            unit_cost numeric(18,4) NOT NULL,
            received_at timestamptz NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'open',
            CONSTRAINT fk_cost_layer_item FOREIGN KEY (tenant_id, item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT fk_cost_layer_warehouse FOREIGN KEY (tenant_id, warehouse_id) REFERENCES inventory.warehouse (tenant_id, id),
            CONSTRAINT fk_cost_layer_batch FOREIGN KEY (tenant_id, batch_id) REFERENCES inventory.batch (tenant_id, id),
            CONSTRAINT fk_cost_layer_receipt FOREIGN KEY (tenant_id, receipt_movement_id) REFERENCES inventory.stock_movement (tenant_id, id),
            CONSTRAINT uq_cost_layer_receipt UNIQUE (tenant_id, receipt_movement_id),
            CONSTRAINT uq_cost_layer_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_cost_layer_quantity CHECK (quantity_opening > 0 AND quantity_remaining >= 0 AND quantity_remaining <= quantity_opening),
            CONSTRAINT ck_cost_layer_cost CHECK (unit_cost >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_cost_layer_item ON inventory.cost_layer (tenant_id, item_id, received_at)")
    op.execute("CREATE INDEX ix_cost_layer_warehouse ON inventory.cost_layer (tenant_id, warehouse_id)")
    op.execute("CREATE INDEX ix_cost_layer_status ON inventory.cost_layer (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE inventory.stock_count (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            warehouse_id uuid NOT NULL,
            count_number varchar(60) NOT NULL,
            counted_at timestamptz NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            posted_by uuid REFERENCES identity."user" (id),
            posted_at timestamptz,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_stock_count_warehouse FOREIGN KEY (tenant_id, property_id, warehouse_id) REFERENCES inventory.warehouse (tenant_id, property_id, id),
            CONSTRAINT uq_stock_count_number UNIQUE (tenant_id, warehouse_id, count_number),
            CONSTRAINT uq_stock_count_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_stock_count_post CHECK (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))
        )
        """
    )
    op.execute("CREATE INDEX ix_stock_count_warehouse ON inventory.stock_count (tenant_id, warehouse_id, counted_at)")
    op.execute("CREATE INDEX ix_stock_count_status ON inventory.stock_count (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE inventory.stock_count_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            stock_count_id uuid NOT NULL,
            item_id uuid NOT NULL,
            location_id uuid,
            batch_id uuid,
            counted_quantity numeric(18,4) NOT NULL,
            system_quantity numeric(18,4) NOT NULL,
            variance_quantity numeric(18,4) NOT NULL,
            unit_cost numeric(18,4) NOT NULL,
            adjustment_movement_id uuid,
            CONSTRAINT fk_count_line_count FOREIGN KEY (tenant_id, property_id, stock_count_id) REFERENCES inventory.stock_count (tenant_id, property_id, id),
            CONSTRAINT fk_count_line_item FOREIGN KEY (tenant_id, item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT fk_count_line_location FOREIGN KEY (tenant_id, property_id, location_id) REFERENCES inventory.location (tenant_id, property_id, id),
            CONSTRAINT fk_count_line_batch FOREIGN KEY (tenant_id, property_id, batch_id) REFERENCES inventory.batch (tenant_id, property_id, id),
            CONSTRAINT fk_count_line_movement FOREIGN KEY (tenant_id, adjustment_movement_id) REFERENCES inventory.stock_movement (tenant_id, id),
            CONSTRAINT ck_count_line_quantity CHECK (counted_quantity >= 0 AND system_quantity >= 0 AND unit_cost >= 0)
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_stock_count_line ON inventory.stock_count_line (tenant_id, stock_count_id, item_id, COALESCE(location_id, {ZERO}), COALESCE(batch_id, {ZERO}))"
    )
    op.execute("CREATE INDEX ix_count_line_count ON inventory.stock_count_line (tenant_id, stock_count_id)")
    op.execute("CREATE INDEX ix_count_line_item ON inventory.stock_count_line (tenant_id, item_id)")
    op.execute("CREATE INDEX ix_count_line_variance ON inventory.stock_count_line (tenant_id, variance_quantity)")

    op.execute(
        """
        CREATE TABLE inventory.reorder_rule (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid,
            item_id uuid NOT NULL,
            warehouse_id uuid,
            reorder_level numeric(18,4) NOT NULL,
            reorder_quantity numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_reorder_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_reorder_item FOREIGN KEY (tenant_id, item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT fk_reorder_warehouse FOREIGN KEY (tenant_id, property_id, warehouse_id) REFERENCES inventory.warehouse (tenant_id, property_id, id),
            CONSTRAINT ck_reorder_quantities CHECK (reorder_level >= 0 AND reorder_quantity > 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_reorder_item ON inventory.reorder_rule (tenant_id, item_id, status)")
    op.execute("CREATE INDEX ix_reorder_warehouse ON inventory.reorder_rule (tenant_id, warehouse_id)")
    op.execute("CREATE INDEX ix_reorder_property ON inventory.reorder_rule (tenant_id, property_id)")

    for table in ("stock_count", "reorder_rule"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON inventory.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in ("stock_movement", "stock_balance", "cost_layer", "stock_count", "stock_count_line", "reorder_rule"):
        op.execute(f"ALTER TABLE inventory.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE inventory.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON inventory.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )

    # Resolve deferred restaurant references to inventory.
    # Both sides use FORCE RLS and FK validation runs as the owner, so the force flag is
    # lifted on the referencing and referenced tables only for these statements.
    deferred = [
        ("restaurant.menu_item", "inventory.item", "fk_menu_item_inventory", "(tenant_id, inventory_item_id)", "(tenant_id, id)"),
        ("restaurant.recipe_version", "inventory.uom", "fk_recipe_version_uom", "(tenant_id, uom_id)", "(tenant_id, id)"),
        ("restaurant.recipe_version_ingredient", "inventory.item", "fk_recipe_ingredient_item", "(tenant_id, inventory_item_id)", "(tenant_id, id)"),
        ("restaurant.recipe_version_ingredient", "inventory.uom", "fk_recipe_ingredient_uom", "(tenant_id, uom_id)", "(tenant_id, id)"),
        ("restaurant.ingredient_consumption", "inventory.item", "fk_consumption_item", "(tenant_id, inventory_item_id)", "(tenant_id, id)"),
        ("restaurant.ingredient_consumption", "inventory.uom", "fk_consumption_uom", "(tenant_id, uom_id)", "(tenant_id, id)"),
        ("restaurant.ingredient_consumption", "inventory.stock_movement", "fk_consumption_movement", "(tenant_id, stock_movement_id)", "(tenant_id, id)"),
        ("restaurant.waste_record", "inventory.item", "fk_waste_item", "(tenant_id, inventory_item_id)", "(tenant_id, id)"),
        ("restaurant.waste_record", "inventory.uom", "fk_waste_uom", "(tenant_id, uom_id)", "(tenant_id, id)"),
        ("restaurant.waste_record", "inventory.stock_movement", "fk_waste_movement", "(tenant_id, stock_movement_id)", "(tenant_id, id)"),
    ]
    for source, target, name, columns, target_columns in deferred:
        op.execute(f"ALTER TABLE {source} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {target} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {source} ADD CONSTRAINT {name} FOREIGN KEY {columns} REFERENCES {target} {target_columns}")
        op.execute(f"ALTER TABLE {source} FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {target} FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    for name in (
        "fk_waste_movement",
        "fk_waste_uom",
        "fk_waste_item",
        "fk_consumption_movement",
        "fk_consumption_uom",
        "fk_consumption_item",
        "fk_recipe_ingredient_uom",
        "fk_recipe_ingredient_item",
        "fk_recipe_version_uom",
        "fk_menu_item_inventory",
    ):
        op.execute(f"ALTER TABLE restaurant.{'menu_item' if name == 'fk_menu_item_inventory' else 'recipe_version' if name == 'fk_recipe_version_uom' else 'recipe_version_ingredient' if name.startswith('fk_recipe_ingredient') else 'ingredient_consumption' if name.startswith('fk_consumption') else 'waste_record'} DROP CONSTRAINT IF EXISTS {name}")
    for table in ("reorder_rule", "stock_count_line", "stock_count", "cost_layer", "stock_balance", "stock_movement"):
        op.execute(f"DROP TABLE IF EXISTS inventory.{table}")
