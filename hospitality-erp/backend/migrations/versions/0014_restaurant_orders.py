"""Restaurant orders, kitchen and payments.

Revision ID: 0014_restaurant_orders
Revises: 0013_restaurant_menus
Create Date: 2026-12-17
"""
from alembic import op

revision = "0014_restaurant_orders"
down_revision = "0013_restaurant_menus"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE restaurant.sales_order (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            outlet_id uuid NOT NULL,
            order_number varchar(40) NOT NULL,
            order_type varchar(30) NOT NULL,
            customer_type varchar(30) NOT NULL,
            source varchar(30) NOT NULL DEFAULT 'pos',
            guest_profile_id uuid,
            reservation_id uuid,
            folio_id uuid,
            status_code varchar(30) NOT NULL REFERENCES restaurant.order_status (code),
            table_reference varchar(40),
            ordered_at timestamptz NOT NULL,
            completed_at timestamptz,
            cancelled_at timestamptz,
            subtotal_amount numeric(18,4) NOT NULL DEFAULT 0,
            discount_amount numeric(18,4) NOT NULL DEFAULT 0,
            tax_amount numeric(18,4) NOT NULL DEFAULT 0,
            service_charge_amount numeric(18,4) NOT NULL DEFAULT 0,
            total_amount numeric(18,4) NOT NULL DEFAULT 0,
            correlation_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_sales_order_outlet FOREIGN KEY (tenant_id, property_id, outlet_id) REFERENCES restaurant.outlet (tenant_id, property_id, id),
            CONSTRAINT fk_sales_order_guest FOREIGN KEY (tenant_id, guest_profile_id) REFERENCES guests.guest_profile (tenant_id, id),
            CONSTRAINT fk_sales_order_reservation FOREIGN KEY (tenant_id, reservation_id) REFERENCES pms.reservation (tenant_id, id),
            CONSTRAINT fk_sales_order_folio FOREIGN KEY (tenant_id, property_id, folio_id) REFERENCES guests.folio (tenant_id, property_id, id),
            CONSTRAINT uq_sales_order_number UNIQUE (tenant_id, outlet_id, order_number),
            CONSTRAINT uq_sales_order_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_sales_order_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_sales_order_amounts CHECK (subtotal_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0),
            CONSTRAINT ck_sales_order_completion CHECK (status_code <> 'completed' OR completed_at IS NOT NULL),
            CONSTRAINT ck_sales_order_cancel CHECK (status_code NOT IN ('cancelled', 'voided') OR cancelled_at IS NOT NULL)
        )
        """
    )
    op.execute("CREATE INDEX ix_sales_order_outlet ON restaurant.sales_order (tenant_id, outlet_id, ordered_at)")
    op.execute("CREATE INDEX ix_sales_order_guest ON restaurant.sales_order (tenant_id, guest_profile_id)")
    op.execute("CREATE INDEX ix_sales_order_folio ON restaurant.sales_order (tenant_id, folio_id)")
    op.execute("CREATE INDEX ix_sales_order_status ON restaurant.sales_order (tenant_id, status_code, ordered_at)")

    op.execute(
        """
        CREATE TABLE restaurant.order_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            sales_order_id uuid NOT NULL,
            idempotency_key varchar(120) NOT NULL,
            line_no integer NOT NULL,
            menu_item_id uuid,
            meal_package_revision_id uuid,
            recipe_version_id uuid,
            description varchar(255) NOT NULL,
            quantity numeric(18,4) NOT NULL,
            unit_price numeric(18,4) NOT NULL,
            discount_amount numeric(18,4) NOT NULL DEFAULT 0,
            tax_amount numeric(18,4) NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_order_line_order FOREIGN KEY (tenant_id, property_id, sales_order_id) REFERENCES restaurant.sales_order (tenant_id, property_id, id),
            CONSTRAINT fk_order_line_item FOREIGN KEY (tenant_id, menu_item_id) REFERENCES restaurant.menu_item (tenant_id, id),
            -- meal_package_revision_id and recipe_version_id are added with the meal package/recipe tables.
            CONSTRAINT uq_order_line_idempotency UNIQUE (tenant_id, sales_order_id, idempotency_key),
            CONSTRAINT uq_order_line_no UNIQUE (tenant_id, sales_order_id, line_no),
            CONSTRAINT uq_order_line_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_order_line_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_order_line_amounts CHECK (quantity > 0 AND unit_price >= 0 AND discount_amount >= 0 AND tax_amount >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_order_line_order ON restaurant.order_line (tenant_id, sales_order_id, line_no)")
    op.execute("CREATE INDEX ix_order_line_item ON restaurant.order_line (tenant_id, menu_item_id)")

    op.execute(
        """
        CREATE TABLE restaurant.order_line_tax (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            order_line_id uuid NOT NULL,
            tax_code_id uuid NOT NULL,
            calculation_order integer NOT NULL,
            tax_rate numeric(12,6) NOT NULL,
            tax_amount numeric(18,4) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_order_line_tax_line FOREIGN KEY (tenant_id, property_id, order_line_id) REFERENCES restaurant.order_line (tenant_id, property_id, id),
            -- tax_code_id -> finance.tax_code is added with the finance schema.
            CONSTRAINT uq_order_line_tax UNIQUE (tenant_id, order_line_id, tax_code_id, calculation_order),
            CONSTRAINT ck_order_line_tax_amount CHECK (tax_rate >= 0 AND tax_amount >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_order_line_tax_line ON restaurant.order_line_tax (tenant_id, order_line_id, calculation_order)")
    op.execute("CREATE INDEX ix_order_line_tax_code ON restaurant.order_line_tax (tenant_id, tax_code_id)")

    op.execute(
        """
        CREATE TABLE restaurant.order_discount (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            sales_order_id uuid NOT NULL,
            order_line_id uuid,
            applied_by uuid NOT NULL REFERENCES identity."user" (id),
            code varchar(40) NOT NULL,
            discount_type varchar(20) NOT NULL,
            amount numeric(18,4) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_order_discount_order FOREIGN KEY (tenant_id, property_id, sales_order_id) REFERENCES restaurant.sales_order (tenant_id, property_id, id),
            CONSTRAINT fk_order_discount_line FOREIGN KEY (tenant_id, property_id, order_line_id) REFERENCES restaurant.order_line (tenant_id, property_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_order_discount_order ON restaurant.order_discount (tenant_id, sales_order_id)")
    op.execute("CREATE INDEX ix_order_discount_line ON restaurant.order_discount (tenant_id, order_line_id)")
    op.execute("CREATE INDEX ix_order_discount_code ON restaurant.order_discount (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE restaurant.kitchen_ticket (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            sales_order_id uuid NOT NULL,
            station varchar(60) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'pending',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_kitchen_ticket_order FOREIGN KEY (tenant_id, property_id, sales_order_id) REFERENCES restaurant.sales_order (tenant_id, property_id, id),
            CONSTRAINT uq_kitchen_ticket_scope_id UNIQUE (tenant_id, property_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_kitchen_ticket_order ON restaurant.kitchen_ticket (tenant_id, sales_order_id)")
    op.execute("CREATE INDEX ix_kitchen_ticket_station_status ON restaurant.kitchen_ticket (tenant_id, station, status, created_at)")

    op.execute(
        """
        CREATE TABLE restaurant.kitchen_ticket_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            kitchen_ticket_id uuid NOT NULL,
            order_line_id uuid NOT NULL,
            quantity numeric(18,4) NOT NULL,
            prepared_quantity numeric(18,4) NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'pending',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_ticket_line_ticket FOREIGN KEY (tenant_id, property_id, kitchen_ticket_id) REFERENCES restaurant.kitchen_ticket (tenant_id, property_id, id),
            CONSTRAINT fk_ticket_line_order_line FOREIGN KEY (tenant_id, property_id, order_line_id) REFERENCES restaurant.order_line (tenant_id, property_id, id),
            CONSTRAINT uq_ticket_line UNIQUE (tenant_id, kitchen_ticket_id, order_line_id),
            CONSTRAINT ck_ticket_line_quantity CHECK (quantity > 0 AND prepared_quantity >= 0 AND prepared_quantity <= quantity)
        )
        """
    )
    op.execute("CREATE INDEX ix_ticket_line_ticket ON restaurant.kitchen_ticket_line (tenant_id, kitchen_ticket_id, status)")
    op.execute("CREATE INDEX ix_ticket_line_order_line ON restaurant.kitchen_ticket_line (tenant_id, order_line_id)")

    op.execute(
        """
        CREATE TABLE restaurant.ingredient_consumption (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            order_line_id uuid NOT NULL,
            recipe_version_id uuid,
            inventory_item_id uuid,
            uom_id uuid,
            stock_movement_id uuid,
            quantity numeric(18,4) NOT NULL,
            unit_cost numeric(18,4) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_ingredient_consumption_line FOREIGN KEY (tenant_id, property_id, order_line_id) REFERENCES restaurant.order_line (tenant_id, property_id, id)
            -- recipe_version_id, inventory_item_id, uom_id and stock_movement_id are added with their schemas.
        )
        """
    )
    op.execute("CREATE INDEX ix_ingredient_consumption_order_line ON restaurant.ingredient_consumption (tenant_id, order_line_id)")
    op.execute("CREATE INDEX ix_ingredient_consumption_item ON restaurant.ingredient_consumption (tenant_id, inventory_item_id)")
    op.execute("CREATE INDEX ix_ingredient_consumption_movement ON restaurant.ingredient_consumption (tenant_id, stock_movement_id)")

    op.execute(
        """
        CREATE TABLE restaurant.waste_record (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            outlet_id uuid NOT NULL,
            inventory_item_id uuid,
            menu_item_id uuid,
            uom_id uuid,
            stock_movement_id uuid,
            quantity numeric(18,4) NOT NULL,
            cost_amount numeric(18,4) NOT NULL,
            reason varchar(40) NOT NULL,
            occurred_at timestamptz NOT NULL,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_waste_outlet FOREIGN KEY (tenant_id, property_id, outlet_id) REFERENCES restaurant.outlet (tenant_id, property_id, id),
            CONSTRAINT fk_waste_menu_item FOREIGN KEY (tenant_id, menu_item_id) REFERENCES restaurant.menu_item (tenant_id, id)
            -- inventory_item_id, uom_id and stock_movement_id are added with the inventory schema.
        )
        """
    )
    op.execute("CREATE INDEX ix_waste_outlet ON restaurant.waste_record (tenant_id, outlet_id, occurred_at)")
    op.execute("CREATE INDEX ix_waste_item ON restaurant.waste_record (tenant_id, inventory_item_id)")
    op.execute("CREATE INDEX ix_waste_reason ON restaurant.waste_record (tenant_id, reason, occurred_at)")

    op.execute(
        """
        CREATE TABLE restaurant.payment (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            sales_order_id uuid NOT NULL,
            folio_payment_id uuid,
            idempotency_key varchar(120) NOT NULL,
            method varchar(30) NOT NULL,
            amount numeric(18,4) NOT NULL,
            paid_at timestamptz NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'captured',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_restaurant_payment_order FOREIGN KEY (tenant_id, property_id, sales_order_id) REFERENCES restaurant.sales_order (tenant_id, property_id, id),
            CONSTRAINT fk_restaurant_payment_folio FOREIGN KEY (tenant_id, folio_payment_id) REFERENCES guests.folio_payment (tenant_id, id),
            CONSTRAINT uq_restaurant_payment_idempotency UNIQUE (tenant_id, sales_order_id, idempotency_key),
            CONSTRAINT uq_restaurant_payment_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_restaurant_payment_amount CHECK (amount > 0),
            CONSTRAINT ck_folio_payment_method CHECK (method <> 'folio_charge' OR folio_payment_id IS NOT NULL),
            CONSTRAINT ck_restaurant_payment_status CHECK (status IN ('captured', 'voided', 'refunded'))
        )
        """
    )
    op.execute("CREATE INDEX ix_restaurant_payment_order ON restaurant.payment (tenant_id, sales_order_id, paid_at)")
    op.execute("CREATE INDEX ix_restaurant_payment_folio ON restaurant.payment (tenant_id, folio_payment_id)")
    op.execute("CREATE INDEX ix_restaurant_payment_status ON restaurant.payment (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE restaurant.folio_charge_request (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            sales_order_id uuid NOT NULL,
            folio_id uuid NOT NULL,
            guest_profile_id uuid NOT NULL,
            idempotency_key varchar(120) NOT NULL,
            amount numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'pending',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_folio_charge_order FOREIGN KEY (tenant_id, property_id, sales_order_id) REFERENCES restaurant.sales_order (tenant_id, property_id, id),
            CONSTRAINT fk_folio_charge_folio FOREIGN KEY (tenant_id, property_id, folio_id) REFERENCES guests.folio (tenant_id, property_id, id),
            CONSTRAINT fk_folio_charge_guest FOREIGN KEY (tenant_id, guest_profile_id) REFERENCES guests.guest_profile (tenant_id, id),
            CONSTRAINT uq_folio_charge_request UNIQUE (tenant_id, sales_order_id, folio_id, idempotency_key),
            CONSTRAINT ck_folio_charge_amount CHECK (amount > 0),
            CONSTRAINT ck_folio_charge_status CHECK (status IN ('pending', 'posted', 'rejected', 'cancelled'))
        )
        """
    )
    op.execute("CREATE INDEX ix_folio_charge_order ON restaurant.folio_charge_request (tenant_id, sales_order_id)")
    op.execute("CREATE INDEX ix_folio_charge_folio ON restaurant.folio_charge_request (tenant_id, folio_id)")
    op.execute("CREATE INDEX ix_folio_charge_status ON restaurant.folio_charge_request (tenant_id, status, created_at)")

    tables = [
        "sales_order",
        "order_line",
        "order_line_tax",
        "order_discount",
        "kitchen_ticket",
        "kitchen_ticket_line",
        "ingredient_consumption",
        "waste_record",
        "payment",
        "folio_charge_request",
    ]
    no_updated = {"order_line_tax", "order_discount", "ingredient_consumption", "waste_record"}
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
    for table in (
        "folio_charge_request",
        "payment",
        "waste_record",
        "ingredient_consumption",
        "kitchen_ticket_line",
        "kitchen_ticket",
        "order_discount",
        "order_line_tax",
        "order_line",
        "sales_order",
    ):
        op.execute(f"DROP TABLE IF EXISTS restaurant.{table}")
