"""Procurement: purchase orders, goods receipts and approval links.

Revision ID: 0019_procurement_orders
Revises: 0018_procurement_foundation
Create Date: 2026-12-17
"""
from alembic import op

revision = "0019_procurement_orders"
down_revision = "0018_procurement_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE procurement.purchase_order (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            legal_entity_id uuid NOT NULL,
            supplier_id uuid NOT NULL,
            purchase_request_id uuid,
            amends_purchase_order_id uuid,
            order_number varchar(40) NOT NULL,
            order_date date NOT NULL,
            expected_date date,
            status varchar(30) NOT NULL DEFAULT 'draft',
            issued_by uuid REFERENCES identity."user" (id),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_purchase_order_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_purchase_order_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_purchase_order_supplier FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id),
            CONSTRAINT fk_purchase_order_request FOREIGN KEY (tenant_id, property_id, purchase_request_id) REFERENCES procurement.purchase_request (tenant_id, property_id, id),
            CONSTRAINT fk_purchase_order_amends FOREIGN KEY (tenant_id, amends_purchase_order_id) REFERENCES procurement.purchase_order (tenant_id, id),
            CONSTRAINT uq_purchase_order_number UNIQUE (tenant_id, property_id, order_number),
            CONSTRAINT uq_purchase_order_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_purchase_order_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_purchase_order_status CHECK (status IN ('draft', 'pending_approval', 'approved', 'issued', 'partially_received', 'received', 'closed', 'cancelled'))
        )
        """
    )
    op.execute("CREATE INDEX ix_purchase_order_property ON procurement.purchase_order (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_purchase_order_supplier ON procurement.purchase_order (tenant_id, supplier_id)")
    op.execute("CREATE INDEX ix_purchase_order_request ON procurement.purchase_order (tenant_id, purchase_request_id)")
    op.execute("CREATE INDEX ix_purchase_order_status ON procurement.purchase_order (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE procurement.purchase_order_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            purchase_order_id uuid NOT NULL,
            line_no integer NOT NULL,
            inventory_item_id uuid NOT NULL,
            uom_id uuid NOT NULL,
            ordered_quantity numeric(18,4) NOT NULL,
            received_quantity numeric(18,4) NOT NULL DEFAULT 0,
            returned_quantity numeric(18,4) NOT NULL DEFAULT 0,
            unit_cost numeric(18,4) NOT NULL,
            tax_code_id uuid,
            status varchar(20) NOT NULL DEFAULT 'open',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_po_line_order FOREIGN KEY (tenant_id, property_id, purchase_order_id) REFERENCES procurement.purchase_order (tenant_id, property_id, id),
            CONSTRAINT fk_po_line_item FOREIGN KEY (tenant_id, inventory_item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT fk_po_line_uom FOREIGN KEY (tenant_id, uom_id) REFERENCES inventory.uom (tenant_id, id),
            CONSTRAINT uq_purchase_order_line UNIQUE (tenant_id, purchase_order_id, line_no),
            CONSTRAINT uq_purchase_order_line_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_po_line_quantities CHECK (ordered_quantity > 0 AND received_quantity >= 0 AND returned_quantity >= 0 AND received_quantity <= ordered_quantity),
            CONSTRAINT ck_po_line_cost CHECK (unit_cost >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_po_line_order ON procurement.purchase_order_line (tenant_id, purchase_order_id)")
    op.execute("CREATE INDEX ix_po_line_item ON procurement.purchase_order_line (tenant_id, inventory_item_id)")

    op.execute(
        """
        CREATE TABLE procurement.goods_receipt (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            legal_entity_id uuid NOT NULL,
            supplier_id uuid NOT NULL,
            purchase_order_id uuid,
            warehouse_id uuid NOT NULL,
            receipt_number varchar(40) NOT NULL,
            received_date date NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            posted_by uuid REFERENCES identity."user" (id),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_goods_receipt_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_goods_receipt_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_goods_receipt_supplier FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id),
            CONSTRAINT fk_goods_receipt_order FOREIGN KEY (tenant_id, property_id, purchase_order_id) REFERENCES procurement.purchase_order (tenant_id, property_id, id),
            CONSTRAINT fk_goods_receipt_warehouse FOREIGN KEY (tenant_id, property_id, warehouse_id) REFERENCES inventory.warehouse (tenant_id, property_id, id),
            CONSTRAINT uq_goods_receipt_number UNIQUE (tenant_id, property_id, receipt_number),
            CONSTRAINT uq_goods_receipt_scope_id UNIQUE (tenant_id, property_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_goods_receipt_property ON procurement.goods_receipt (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_goods_receipt_order ON procurement.goods_receipt (tenant_id, purchase_order_id)")
    op.execute("CREATE INDEX ix_goods_receipt_supplier ON procurement.goods_receipt (tenant_id, supplier_id)")

    op.execute(
        """
        CREATE TABLE procurement.goods_receipt_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            goods_receipt_id uuid NOT NULL,
            purchase_order_line_id uuid,
            inventory_item_id uuid NOT NULL,
            uom_id uuid NOT NULL,
            location_id uuid,
            batch_id uuid,
            stock_movement_id uuid,
            line_no integer NOT NULL,
            received_quantity numeric(18,4) NOT NULL,
            unit_cost numeric(18,4) NOT NULL,
            total_cost numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'received',
            CONSTRAINT fk_receipt_line_receipt FOREIGN KEY (tenant_id, property_id, goods_receipt_id) REFERENCES procurement.goods_receipt (tenant_id, property_id, id),
            CONSTRAINT fk_receipt_line_order_line FOREIGN KEY (tenant_id, property_id, purchase_order_line_id) REFERENCES procurement.purchase_order_line (tenant_id, property_id, id),
            CONSTRAINT fk_receipt_line_item FOREIGN KEY (tenant_id, inventory_item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT fk_receipt_line_uom FOREIGN KEY (tenant_id, uom_id) REFERENCES inventory.uom (tenant_id, id),
            CONSTRAINT fk_receipt_line_location FOREIGN KEY (tenant_id, property_id, location_id) REFERENCES inventory.location (tenant_id, property_id, id),
            CONSTRAINT fk_receipt_line_batch FOREIGN KEY (tenant_id, property_id, batch_id) REFERENCES inventory.batch (tenant_id, property_id, id),
            CONSTRAINT fk_receipt_line_movement FOREIGN KEY (tenant_id, stock_movement_id) REFERENCES inventory.stock_movement (tenant_id, id),
            CONSTRAINT uq_goods_receipt_line UNIQUE (tenant_id, goods_receipt_id, line_no),
            CONSTRAINT uq_goods_receipt_line_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_receipt_line_amounts CHECK (received_quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_receipt_line_receipt ON procurement.goods_receipt_line (tenant_id, goods_receipt_id)")
    op.execute("CREATE INDEX ix_receipt_line_order_line ON procurement.goods_receipt_line (tenant_id, purchase_order_line_id)")
    op.execute("CREATE INDEX ix_receipt_line_movement ON procurement.goods_receipt_line (tenant_id, stock_movement_id)")

    for table in ("purchase_order", "purchase_order_line", "goods_receipt"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON procurement.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in ("purchase_order", "purchase_order_line", "goods_receipt", "goods_receipt_line"):
        op.execute(f"ALTER TABLE procurement.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE procurement.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON procurement.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )

    # Approval links and per-step uniqueness now that purchase_order exists.
    op.execute("ALTER TABLE procurement.purchase_approval NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE procurement.purchase_order NO FORCE ROW LEVEL SECURITY")
    op.execute(
        "ALTER TABLE procurement.purchase_approval ADD CONSTRAINT fk_approval_order "
        "FOREIGN KEY (tenant_id, property_id, purchase_order_id) REFERENCES procurement.purchase_order (tenant_id, property_id, id)"
    )
    op.execute("ALTER TABLE procurement.purchase_approval FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE procurement.purchase_order FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE UNIQUE INDEX uq_request_approval_step ON procurement.purchase_approval (tenant_id, purchase_request_id, step_no) "
        "WHERE purchase_request_id IS NOT NULL"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_order_approval_step ON procurement.purchase_approval (tenant_id, purchase_order_id, step_no) "
        "WHERE purchase_order_id IS NOT NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS procurement.uq_order_approval_step")
    op.execute("DROP INDEX IF EXISTS procurement.uq_request_approval_step")
    op.execute("ALTER TABLE procurement.purchase_approval DROP CONSTRAINT IF EXISTS fk_approval_order")
    for table in ("goods_receipt_line", "goods_receipt", "purchase_order_line", "purchase_order"):
        op.execute(f"DROP TABLE IF EXISTS procurement.{table}")
