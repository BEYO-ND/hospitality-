"""Procurement: supplier invoices, returns, statements and payment requests.

Revision ID: 0020_procurement_invoices
Revises: 0019_procurement_orders
Create Date: 2026-12-17
"""
from alembic import op

revision = "0020_procurement_invoices"
down_revision = "0019_procurement_orders"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE procurement.supplier_invoice (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            legal_entity_id uuid NOT NULL,
            supplier_id uuid NOT NULL,
            purchase_order_id uuid,
            goods_receipt_id uuid,
            finance_ap_invoice_id uuid,
            invoice_number varchar(80) NOT NULL,
            invoice_date date NOT NULL,
            due_date date,
            total_amount numeric(18,4) NOT NULL,
            tax_amount numeric(18,4) NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'draft',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_supplier_invoice_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_supplier_invoice_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_supplier_invoice_supplier FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id),
            CONSTRAINT fk_supplier_invoice_order FOREIGN KEY (tenant_id, property_id, purchase_order_id) REFERENCES procurement.purchase_order (tenant_id, property_id, id),
            CONSTRAINT fk_supplier_invoice_receipt FOREIGN KEY (tenant_id, property_id, goods_receipt_id) REFERENCES procurement.goods_receipt (tenant_id, property_id, id),
            -- finance_ap_invoice_id -> finance.ap_invoice is added with the finance schema.
            CONSTRAINT uq_supplier_invoice_number UNIQUE (tenant_id, property_id, supplier_id, invoice_number),
            CONSTRAINT uq_supplier_invoice_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_supplier_invoice_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_invoice_dates CHECK (due_date IS NULL OR due_date >= invoice_date),
            CONSTRAINT ck_invoice_amounts CHECK (total_amount >= 0 AND tax_amount >= 0),
            CONSTRAINT ck_invoice_status CHECK (status IN ('draft', 'submitted', 'approved', 'posted', 'paid', 'cancelled'))
        )
        """
    )
    op.execute("CREATE INDEX ix_supplier_invoice_property ON procurement.supplier_invoice (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_supplier_invoice_supplier ON procurement.supplier_invoice (tenant_id, supplier_id)")
    op.execute("CREATE INDEX ix_supplier_invoice_order ON procurement.supplier_invoice (tenant_id, purchase_order_id)")

    op.execute(
        """
        CREATE TABLE procurement.supplier_invoice_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            supplier_invoice_id uuid NOT NULL,
            purchase_order_line_id uuid,
            goods_receipt_line_id uuid,
            inventory_item_id uuid,
            uom_id uuid,
            tax_code_id uuid,
            expense_account_id uuid,
            line_no integer NOT NULL,
            quantity numeric(18,4) NOT NULL,
            unit_cost numeric(18,4) NOT NULL,
            tax_amount numeric(18,4) NOT NULL DEFAULT 0,
            CONSTRAINT fk_invoice_line_invoice FOREIGN KEY (tenant_id, property_id, supplier_invoice_id) REFERENCES procurement.supplier_invoice (tenant_id, property_id, id),
            CONSTRAINT fk_invoice_line_order_line FOREIGN KEY (tenant_id, property_id, purchase_order_line_id) REFERENCES procurement.purchase_order_line (tenant_id, property_id, id),
            CONSTRAINT fk_invoice_line_receipt_line FOREIGN KEY (tenant_id, property_id, goods_receipt_line_id) REFERENCES procurement.goods_receipt_line (tenant_id, property_id, id),
            CONSTRAINT fk_invoice_line_item FOREIGN KEY (tenant_id, inventory_item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT fk_invoice_line_uom FOREIGN KEY (tenant_id, uom_id) REFERENCES inventory.uom (tenant_id, id),
            -- tax_code_id -> finance.tax_code and expense_account_id -> finance.account are added with finance.
            CONSTRAINT uq_supplier_invoice_line UNIQUE (tenant_id, supplier_invoice_id, line_no),
            CONSTRAINT ck_invoice_line_amounts CHECK (quantity > 0 AND unit_cost >= 0 AND tax_amount >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_invoice_line_invoice ON procurement.supplier_invoice_line (tenant_id, supplier_invoice_id)")
    op.execute("CREATE INDEX ix_invoice_line_order_line ON procurement.supplier_invoice_line (tenant_id, purchase_order_line_id)")
    op.execute("CREATE INDEX ix_invoice_line_receipt_line ON procurement.supplier_invoice_line (tenant_id, goods_receipt_line_id)")

    op.execute(
        """
        CREATE TABLE procurement.supplier_return (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            legal_entity_id uuid NOT NULL,
            supplier_id uuid NOT NULL,
            goods_receipt_id uuid,
            return_number varchar(40) NOT NULL,
            return_date date NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            posted_by uuid REFERENCES identity."user" (id),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_supplier_return_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_supplier_return_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_supplier_return_supplier FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id),
            CONSTRAINT fk_supplier_return_receipt FOREIGN KEY (tenant_id, property_id, goods_receipt_id) REFERENCES procurement.goods_receipt (tenant_id, property_id, id),
            CONSTRAINT uq_supplier_return_number UNIQUE (tenant_id, property_id, return_number),
            CONSTRAINT uq_supplier_return_scope_id UNIQUE (tenant_id, property_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_supplier_return_property ON procurement.supplier_return (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_supplier_return_supplier ON procurement.supplier_return (tenant_id, supplier_id)")

    op.execute(
        """
        CREATE TABLE procurement.supplier_return_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            supplier_return_id uuid NOT NULL,
            goods_receipt_line_id uuid NOT NULL,
            inventory_item_id uuid NOT NULL,
            uom_id uuid NOT NULL,
            location_id uuid,
            batch_id uuid,
            stock_movement_id uuid,
            line_no integer NOT NULL,
            returned_quantity numeric(18,4) NOT NULL,
            unit_cost numeric(18,4) NOT NULL,
            total_cost numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            CONSTRAINT fk_return_line_return FOREIGN KEY (tenant_id, property_id, supplier_return_id) REFERENCES procurement.supplier_return (tenant_id, property_id, id),
            CONSTRAINT fk_return_line_receipt_line FOREIGN KEY (tenant_id, property_id, goods_receipt_line_id) REFERENCES procurement.goods_receipt_line (tenant_id, property_id, id),
            CONSTRAINT fk_return_line_item FOREIGN KEY (tenant_id, inventory_item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT fk_return_line_uom FOREIGN KEY (tenant_id, uom_id) REFERENCES inventory.uom (tenant_id, id),
            CONSTRAINT fk_return_line_location FOREIGN KEY (tenant_id, property_id, location_id) REFERENCES inventory.location (tenant_id, property_id, id),
            CONSTRAINT fk_return_line_batch FOREIGN KEY (tenant_id, property_id, batch_id) REFERENCES inventory.batch (tenant_id, property_id, id),
            CONSTRAINT fk_return_line_movement FOREIGN KEY (tenant_id, stock_movement_id) REFERENCES inventory.stock_movement (tenant_id, id),
            CONSTRAINT uq_supplier_return_line UNIQUE (tenant_id, supplier_return_id, line_no),
            CONSTRAINT ck_return_line_amounts CHECK (returned_quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_return_line_return ON procurement.supplier_return_line (tenant_id, supplier_return_id)")

    op.execute(
        """
        CREATE TABLE procurement.supplier_statement (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            legal_entity_id uuid NOT NULL,
            supplier_id uuid NOT NULL,
            statement_number varchar(60) NOT NULL,
            period_start date NOT NULL,
            period_end date NOT NULL,
            statement_date date NOT NULL,
            total_amount numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_statement_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_statement_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_statement_supplier FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id),
            CONSTRAINT uq_supplier_statement UNIQUE (tenant_id, property_id, supplier_id, statement_number),
            CONSTRAINT ck_statement_period CHECK (period_end >= period_start AND statement_date >= period_end),
            CONSTRAINT ck_statement_amount CHECK (total_amount >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_statement_supplier ON procurement.supplier_statement (tenant_id, supplier_id)")
    op.execute("CREATE INDEX ix_statement_period ON procurement.supplier_statement (tenant_id, period_start, period_end)")

    op.execute(
        """
        CREATE TABLE procurement.supplier_payment_request (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            legal_entity_id uuid NOT NULL,
            supplier_id uuid NOT NULL,
            supplier_invoice_id uuid,
            finance_payment_id uuid,
            amount numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'pending',
            approved_by uuid REFERENCES identity."user" (id),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_payment_request_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_payment_request_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_payment_request_supplier FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id),
            CONSTRAINT fk_payment_request_invoice FOREIGN KEY (tenant_id, property_id, supplier_invoice_id) REFERENCES procurement.supplier_invoice (tenant_id, property_id, id),
            -- finance_payment_id -> finance.payment is added with the finance schema.
            CONSTRAINT ck_payment_request_amount CHECK (amount > 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_payment_request_property ON procurement.supplier_payment_request (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_payment_request_supplier ON procurement.supplier_payment_request (tenant_id, supplier_id)")
    op.execute("CREATE INDEX ix_payment_request_invoice ON procurement.supplier_payment_request (tenant_id, supplier_invoice_id)")

    for table in ("supplier_invoice", "supplier_return", "supplier_statement", "supplier_payment_request"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON procurement.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in (
        "supplier_invoice",
        "supplier_invoice_line",
        "supplier_return",
        "supplier_return_line",
        "supplier_statement",
        "supplier_payment_request",
    ):
        op.execute(f"ALTER TABLE procurement.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE procurement.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON procurement.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in ("supplier_payment_request", "supplier_statement", "supplier_return_line", "supplier_return", "supplier_invoice_line", "supplier_invoice"):
        op.execute(f"DROP TABLE IF EXISTS procurement.{table}")
