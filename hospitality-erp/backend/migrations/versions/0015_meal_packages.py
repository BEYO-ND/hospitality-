"""Meal packages and recipes (R-20).

Revision ID: 0015_meal_packages
Revises: 0014_restaurant_orders
Create Date: 2026-12-17
"""
from alembic import op

revision = "0015_meal_packages"
down_revision = "0014_restaurant_orders"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE restaurant.meal_package (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            outlet_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            description text,
            status varchar(20) NOT NULL DEFAULT 'draft',
            current_price_amount numeric(18,4) NOT NULL,
            current_revision_no integer NOT NULL DEFAULT 0,
            effective_from date NOT NULL,
            effective_to date,
            tax_code_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            updated_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_meal_package_outlet FOREIGN KEY (tenant_id, property_id, outlet_id) REFERENCES restaurant.outlet (tenant_id, property_id, id),
            CONSTRAINT uq_meal_package_code UNIQUE (tenant_id, outlet_id, code),
            CONSTRAINT uq_meal_package_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_meal_package_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_meal_package_price CHECK (current_price_amount >= 0),
            CONSTRAINT ck_meal_package_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_meal_package_status CHECK (status IN ('draft', 'active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_meal_package_outlet ON restaurant.meal_package (tenant_id, outlet_id)")
    op.execute("CREATE INDEX ix_meal_package_code ON restaurant.meal_package (tenant_id, outlet_id, code)")
    op.execute("CREATE INDEX ix_meal_package_effective ON restaurant.meal_package (tenant_id, effective_from, effective_to)")

    op.execute(
        """
        CREATE TABLE restaurant.meal_package_revision (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            meal_package_id uuid NOT NULL,
            revision_no integer NOT NULL,
            code_snapshot varchar(40) NOT NULL,
            name_snapshot varchar(160) NOT NULL,
            description_snapshot text,
            price_amount numeric(18,4) NOT NULL,
            tax_code_id uuid,
            status_snapshot varchar(20) NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            change_reason varchar(160),
            changed_by uuid NOT NULL REFERENCES identity."user" (id),
            changed_at timestamptz NOT NULL,
            CONSTRAINT fk_package_revision_package FOREIGN KEY (tenant_id, property_id, meal_package_id) REFERENCES restaurant.meal_package (tenant_id, property_id, id),
            CONSTRAINT uq_meal_package_revision UNIQUE (tenant_id, meal_package_id, revision_no),
            CONSTRAINT uq_meal_package_revision_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_meal_package_revision_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_meal_package_revision_price CHECK (price_amount >= 0),
            CONSTRAINT ck_meal_package_revision_dates CHECK (effective_to IS NULL OR effective_to >= effective_from)
        )
        """
    )
    op.execute("CREATE INDEX ix_package_revision_package ON restaurant.meal_package_revision (tenant_id, meal_package_id, revision_no)")
    op.execute("CREATE INDEX ix_package_revision_changed ON restaurant.meal_package_revision (tenant_id, changed_at)")

    op.execute(
        """
        CREATE TABLE restaurant.meal_package_item (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            meal_package_id uuid NOT NULL,
            menu_item_id uuid NOT NULL,
            quantity numeric(18,4) NOT NULL,
            sort_order integer NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_package_item_package FOREIGN KEY (tenant_id, property_id, meal_package_id) REFERENCES restaurant.meal_package (tenant_id, property_id, id),
            CONSTRAINT fk_package_item_menu_item FOREIGN KEY (tenant_id, menu_item_id) REFERENCES restaurant.menu_item (tenant_id, id),
            CONSTRAINT uq_meal_package_item UNIQUE (tenant_id, meal_package_id, menu_item_id),
            CONSTRAINT ck_meal_package_item_quantity CHECK (quantity > 0),
            CONSTRAINT ck_meal_package_item_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_package_item_package ON restaurant.meal_package_item (tenant_id, meal_package_id, sort_order)")
    op.execute("CREATE INDEX ix_package_item_menu_item ON restaurant.meal_package_item (tenant_id, menu_item_id)")

    op.execute(
        """
        CREATE TABLE restaurant.meal_package_revision_item (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            meal_package_revision_id uuid NOT NULL,
            menu_item_id uuid NOT NULL,
            quantity numeric(18,4) NOT NULL,
            unit_price_snapshot numeric(18,4) NOT NULL,
            sort_order integer NOT NULL DEFAULT 0,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_revision_item_revision FOREIGN KEY (tenant_id, property_id, meal_package_revision_id) REFERENCES restaurant.meal_package_revision (tenant_id, property_id, id),
            CONSTRAINT fk_revision_item_menu_item FOREIGN KEY (tenant_id, menu_item_id) REFERENCES restaurant.menu_item (tenant_id, id),
            CONSTRAINT uq_package_revision_item UNIQUE (tenant_id, meal_package_revision_id, menu_item_id),
            CONSTRAINT ck_package_revision_item CHECK (quantity > 0 AND unit_price_snapshot >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_package_revision_item_revision ON restaurant.meal_package_revision_item (tenant_id, meal_package_revision_id, sort_order)")
    op.execute("CREATE INDEX ix_package_revision_item_menu_item ON restaurant.meal_package_revision_item (tenant_id, menu_item_id)")

    op.execute(
        """
        CREATE TABLE restaurant.recipe (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            outlet_id uuid,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            current_version_no integer NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'draft',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            updated_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_recipe_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_recipe_outlet FOREIGN KEY (tenant_id, property_id, outlet_id) REFERENCES restaurant.outlet (tenant_id, property_id, id),
            CONSTRAINT uq_recipe_code UNIQUE (tenant_id, property_id, code),
            CONSTRAINT uq_recipe_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_recipe_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_recipe_status CHECK (status IN ('draft', 'active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_recipe_property ON restaurant.recipe (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_recipe_outlet ON restaurant.recipe (tenant_id, outlet_id)")
    op.execute("CREATE INDEX ix_recipe_code ON restaurant.recipe (tenant_id, property_id, code)")

    op.execute(
        """
        CREATE TABLE restaurant.recipe_version (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            recipe_id uuid NOT NULL,
            version_no integer NOT NULL,
            yield_quantity numeric(18,4) NOT NULL,
            uom_id uuid NOT NULL,
            instructions text,
            status varchar(20) NOT NULL DEFAULT 'draft',
            effective_from date NOT NULL,
            effective_to date,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_recipe_version_recipe FOREIGN KEY (tenant_id, property_id, recipe_id) REFERENCES restaurant.recipe (tenant_id, property_id, id),
            -- uom_id -> inventory.uom is added with the inventory schema.
            CONSTRAINT uq_recipe_version UNIQUE (tenant_id, recipe_id, version_no),
            CONSTRAINT uq_recipe_version_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_recipe_version_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_recipe_version_yield CHECK (yield_quantity > 0),
            CONSTRAINT ck_recipe_version_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_recipe_version_status CHECK (status IN ('draft', 'active', 'expired'))
        )
        """
    )
    op.execute("CREATE INDEX ix_recipe_version_recipe ON restaurant.recipe_version (tenant_id, recipe_id, version_no)")
    op.execute("CREATE INDEX ix_recipe_version_effective ON restaurant.recipe_version (tenant_id, property_id, effective_from, effective_to)")

    op.execute(
        """
        CREATE TABLE restaurant.recipe_version_ingredient (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            recipe_version_id uuid NOT NULL,
            inventory_item_id uuid NOT NULL,
            uom_id uuid NOT NULL,
            quantity numeric(18,4) NOT NULL,
            unit_cost numeric(18,4) NOT NULL,
            waste_factor numeric(18,4) NOT NULL DEFAULT 0,
            sort_order integer NOT NULL DEFAULT 0,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_recipe_ingredient_version FOREIGN KEY (tenant_id, property_id, recipe_version_id) REFERENCES restaurant.recipe_version (tenant_id, property_id, id),
            -- inventory_item_id -> inventory.item and uom_id -> inventory.uom are added with the inventory schema.
            CONSTRAINT uq_recipe_version_ingredient UNIQUE (tenant_id, recipe_version_id, inventory_item_id),
            CONSTRAINT ck_recipe_ingredient_quantity CHECK (quantity > 0 AND unit_cost >= 0 AND waste_factor >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_recipe_ingredient_version ON restaurant.recipe_version_ingredient (tenant_id, recipe_version_id, sort_order)")
    op.execute("CREATE INDEX ix_recipe_ingredient_item ON restaurant.recipe_version_ingredient (tenant_id, inventory_item_id)")

    op.execute(
        """
        CREATE TABLE restaurant.menu_item_recipe (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            menu_item_id uuid NOT NULL,
            recipe_version_id uuid NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_menu_item_recipe_item FOREIGN KEY (tenant_id, menu_item_id) REFERENCES restaurant.menu_item (tenant_id, id),
            CONSTRAINT fk_menu_item_recipe_version FOREIGN KEY (tenant_id, recipe_version_id) REFERENCES restaurant.recipe_version (tenant_id, id),
            CONSTRAINT uq_menu_item_recipe UNIQUE (tenant_id, menu_item_id, recipe_version_id, effective_from),
            CONSTRAINT ck_menu_item_recipe_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_menu_item_recipe_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_menu_item_recipe_item ON restaurant.menu_item_recipe (tenant_id, menu_item_id, effective_from)")
    op.execute("CREATE INDEX ix_menu_item_recipe_version ON restaurant.menu_item_recipe (tenant_id, recipe_version_id)")

    # Resolve the deferred restaurant references from DB-06.
    # The referencing tables use FORCE RLS, and FK validation scans run as the owner,
    # so the force flag is lifted only for these DDL statements and restored immediately.
    deferred = [
        (
            "restaurant.order_line",
            "ALTER TABLE restaurant.order_line ADD CONSTRAINT fk_order_line_package_revision "
            "FOREIGN KEY (tenant_id, meal_package_revision_id) REFERENCES restaurant.meal_package_revision (tenant_id, id)",
        ),
        (
            "restaurant.order_line",
            "ALTER TABLE restaurant.order_line ADD CONSTRAINT fk_order_line_recipe_version "
            "FOREIGN KEY (tenant_id, recipe_version_id) REFERENCES restaurant.recipe_version (tenant_id, id)",
        ),
        (
            "restaurant.ingredient_consumption",
            "ALTER TABLE restaurant.ingredient_consumption ADD CONSTRAINT fk_consumption_recipe_version "
            "FOREIGN KEY (tenant_id, recipe_version_id) REFERENCES restaurant.recipe_version (tenant_id, id)",
        ),
    ]
    for table, statement in deferred:
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(statement)
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")

    tables = [
        "meal_package",
        "meal_package_revision",
        "meal_package_item",
        "meal_package_revision_item",
        "recipe",
        "recipe_version",
        "recipe_version_ingredient",
        "menu_item_recipe",
    ]
    no_updated = {"meal_package_revision", "meal_package_revision_item", "recipe_version", "recipe_version_ingredient"}
    for table in tables:
        if table not in no_updated:
            op.execute(
                f"""
                CREATE TRIGGER trg_{table}_updated_at
                BEFORE UPDATE ON restaurant.{table}
                FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
                """
            )
        op.execute(f"ALTER TABLE restaurant.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE restaurant.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON restaurant.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    op.execute("ALTER TABLE restaurant.ingredient_consumption DROP CONSTRAINT IF EXISTS fk_consumption_recipe_version")
    op.execute("ALTER TABLE restaurant.order_line DROP CONSTRAINT IF EXISTS fk_order_line_recipe_version")
    op.execute("ALTER TABLE restaurant.order_line DROP CONSTRAINT IF EXISTS fk_order_line_package_revision")
    for table in (
        "menu_item_recipe",
        "recipe_version_ingredient",
        "recipe_version",
        "recipe",
        "meal_package_revision_item",
        "meal_package_item",
        "meal_package_revision",
        "meal_package",
    ):
        op.execute(f"DROP TABLE IF EXISTS restaurant.{table}")
