"""Restaurant menus and outlets.

Revision ID: 0013_restaurant_menus
Revises: 0012_guests_folios
Create Date: 2026-12-17
"""
from alembic import op

revision = "0013_restaurant_menus"
down_revision = "0012_guests_folios"
branch_labels = None
depends_on = None

ZERO = "'00000000-0000-0000-0000-000000000000'::uuid"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS restaurant")

    op.execute(
        """
        CREATE TABLE restaurant.order_status (
            code varchar(30) PRIMARY KEY,
            name varchar(80) NOT NULL,
            is_terminal boolean NOT NULL,
            requires_kitchen boolean NOT NULL,
            sort_order integer NOT NULL,
            CONSTRAINT ck_order_status_flags CHECK ((code IN ('completed', 'cancelled', 'voided')) = is_terminal)
        )
        """
    )
    op.execute(
        """
        INSERT INTO restaurant.order_status (code, name, is_terminal, requires_kitchen, sort_order) VALUES
          ('open', 'Open', false, false, 1),
          ('submitted', 'Submitted', false, true, 2),
          ('in_kitchen', 'In kitchen', false, true, 3),
          ('ready', 'Ready', false, false, 4),
          ('completed', 'Completed', true, false, 5),
          ('cancelled', 'Cancelled', true, false, 6),
          ('voided', 'Voided', true, false, 7)
        """
    )

    op.execute(
        """
        CREATE TABLE restaurant.outlet (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            department_id uuid,
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            outlet_type varchar(30) NOT NULL,
            service_charge_policy_code varchar(40),
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_outlet_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_outlet_department FOREIGN KEY (tenant_id, property_id, department_id) REFERENCES property.department (tenant_id, property_id, id),
            CONSTRAINT uq_outlet_code UNIQUE (tenant_id, property_id, code),
            CONSTRAINT uq_outlet_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_outlet_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_outlet_type CHECK (outlet_type IN ('restaurant', 'bar', 'cafe', 'room_service', 'banquet', 'other')),
            CONSTRAINT ck_outlet_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_outlet_property ON restaurant.outlet (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_outlet_code ON restaurant.outlet (tenant_id, property_id, code)")
    op.execute("CREATE INDEX ix_outlet_department ON restaurant.outlet (tenant_id, department_id)")

    op.execute(
        """
        CREATE TABLE restaurant.menu (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            outlet_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            menu_type varchar(30) NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'draft',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_menu_outlet FOREIGN KEY (tenant_id, property_id, outlet_id) REFERENCES restaurant.outlet (tenant_id, property_id, id),
            CONSTRAINT uq_menu_code UNIQUE (tenant_id, outlet_id, code, effective_from),
            CONSTRAINT uq_menu_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_menu_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_menu_status CHECK (status IN ('draft', 'active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_menu_outlet ON restaurant.menu (tenant_id, outlet_id)")
    op.execute("CREATE INDEX ix_menu_effective ON restaurant.menu (tenant_id, property_id, effective_from, effective_to)")

    op.execute(
        """
        CREATE TABLE restaurant.menu_section (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            menu_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            sort_order integer NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_menu_section_menu FOREIGN KEY (tenant_id, menu_id) REFERENCES restaurant.menu (tenant_id, id),
            CONSTRAINT uq_menu_section_code UNIQUE (tenant_id, menu_id, code),
            CONSTRAINT uq_menu_section_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_menu_section_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_menu_section_menu ON restaurant.menu_section (tenant_id, menu_id, sort_order)")

    op.execute(
        """
        CREATE TABLE restaurant.menu_item (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            outlet_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            description text,
            item_type varchar(30) NOT NULL,
            is_stock_tracked boolean NOT NULL DEFAULT false,
            inventory_item_id uuid,
            tax_code_id uuid,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_menu_item_outlet FOREIGN KEY (tenant_id, property_id, outlet_id) REFERENCES restaurant.outlet (tenant_id, property_id, id),
            -- inventory_item_id -> inventory.item and tax_code_id -> finance.tax_code are added with their schemas.
            CONSTRAINT uq_menu_item_code UNIQUE (tenant_id, outlet_id, code),
            CONSTRAINT uq_menu_item_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_menu_item_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_menu_item_outlet ON restaurant.menu_item (tenant_id, outlet_id)")
    op.execute("CREATE INDEX ix_menu_item_inventory ON restaurant.menu_item (tenant_id, inventory_item_id)")
    op.execute("CREATE INDEX ix_menu_item_tax_code ON restaurant.menu_item (tenant_id, tax_code_id)")

    op.execute(
        """
        CREATE TABLE restaurant.menu_item_price (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            outlet_id uuid NOT NULL,
            menu_item_id uuid NOT NULL,
            menu_id uuid,
            amount numeric(18,4) NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_item_price_outlet FOREIGN KEY (tenant_id, property_id, outlet_id) REFERENCES restaurant.outlet (tenant_id, property_id, id),
            CONSTRAINT fk_item_price_item FOREIGN KEY (tenant_id, menu_item_id) REFERENCES restaurant.menu_item (tenant_id, id),
            CONSTRAINT fk_item_price_menu FOREIGN KEY (tenant_id, menu_id) REFERENCES restaurant.menu (tenant_id, id),
            CONSTRAINT ck_item_price_amount CHECK (amount >= 0),
            CONSTRAINT ck_item_price_dates CHECK (effective_to IS NULL OR effective_to >= effective_from)
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_menu_item_price_scope ON restaurant.menu_item_price (tenant_id, menu_item_id, COALESCE(menu_id, {ZERO}), effective_from)"
    )
    op.execute("CREATE INDEX ix_item_price_item ON restaurant.menu_item_price (tenant_id, menu_item_id, effective_from)")
    op.execute("CREATE INDEX ix_item_price_menu ON restaurant.menu_item_price (tenant_id, menu_id)")

    op.execute(
        """
        CREATE TABLE restaurant.menu_section_item (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            menu_section_id uuid NOT NULL,
            menu_item_id uuid NOT NULL,
            sort_order integer NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_section_item_section FOREIGN KEY (tenant_id, menu_section_id) REFERENCES restaurant.menu_section (tenant_id, id),
            CONSTRAINT fk_section_item_item FOREIGN KEY (tenant_id, menu_item_id) REFERENCES restaurant.menu_item (tenant_id, id),
            CONSTRAINT uq_section_item UNIQUE (tenant_id, menu_section_id, menu_item_id),
            CONSTRAINT ck_section_item_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_section_item_section ON restaurant.menu_section_item (tenant_id, menu_section_id, sort_order)")
    op.execute("CREATE INDEX ix_section_item_item ON restaurant.menu_section_item (tenant_id, menu_item_id)")

    for table in ("outlet", "menu", "menu_section", "menu_item", "menu_item_price", "menu_section_item"):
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
    for table in ("menu_section_item", "menu_item_price", "menu_item", "menu_section", "menu", "outlet", "order_status"):
        op.execute(f"DROP TABLE IF EXISTS restaurant.{table}")
