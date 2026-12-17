"""Procurement: suppliers, requests and approvals.

Revision ID: 0018_procurement_foundation
Revises: 0017_inventory_ledger
Create Date: 2026-12-17
"""
from alembic import op

revision = "0018_procurement_foundation"
down_revision = "0017_inventory_ledger"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS procurement")

    op.execute(
        """
        CREATE TABLE procurement.supplier (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(40) NOT NULL,
            name varchar(200) NOT NULL,
            legal_name varchar(200),
            supplier_type varchar(30) NOT NULL,
            tax_id varchar(80),
            payment_term_days integer NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'active',
            address jsonb,
            notes text,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_supplier_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_supplier_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_supplier_type CHECK (supplier_type IN ('goods', 'services', 'both')),
            CONSTRAINT ck_supplier_status CHECK (status IN ('active', 'inactive', 'blocked')),
            CONSTRAINT ck_payment_term_days CHECK (payment_term_days >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_supplier_code ON procurement.supplier (tenant_id, code)")
    op.execute("CREATE INDEX ix_supplier_status ON procurement.supplier (tenant_id, status)")

    # Resolve the deferred inventory.batch.supplier_id reference (both sides use FORCE RLS).
    op.execute("ALTER TABLE inventory.batch NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE procurement.supplier NO FORCE ROW LEVEL SECURITY")
    op.execute(
        "ALTER TABLE inventory.batch ADD CONSTRAINT fk_batch_supplier "
        "FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id)"
    )
    op.execute("ALTER TABLE inventory.batch FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE procurement.supplier FORCE ROW LEVEL SECURITY")

    op.execute(
        """
        CREATE TABLE procurement.supplier_contact (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            supplier_id uuid NOT NULL,
            contact_name varchar(160) NOT NULL,
            role varchar(80),
            email varchar(255),
            phone varchar(80),
            is_primary boolean NOT NULL DEFAULT false,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_supplier_contact_supplier FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id),
            CONSTRAINT ck_contact_channel CHECK (email IS NOT NULL OR phone IS NOT NULL)
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_supplier_primary_contact ON procurement.supplier_contact (tenant_id, supplier_id) WHERE is_primary = true"
    )
    op.execute("CREATE INDEX ix_supplier_contact_supplier ON procurement.supplier_contact (tenant_id, supplier_id)")

    op.execute(
        """
        CREATE TABLE procurement.purchase_request (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL REFERENCES property.property (id),
            department_id uuid,
            request_number varchar(40) NOT NULL,
            requested_by uuid NOT NULL REFERENCES identity."user" (id),
            needed_by date,
            status varchar(30) NOT NULL DEFAULT 'draft',
            notes text,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_purchase_request_department FOREIGN KEY (tenant_id, property_id, department_id)
                REFERENCES property.department (tenant_id, property_id, id),
            CONSTRAINT uq_purchase_request_number UNIQUE (tenant_id, property_id, request_number),
            CONSTRAINT uq_purchase_request_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_purchase_request_status CHECK (status IN ('draft', 'submitted', 'approved', 'rejected', 'ordered', 'cancelled'))
        )
        """
    )
    op.execute("CREATE INDEX ix_purchase_request_property ON procurement.purchase_request (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_purchase_request_department ON procurement.purchase_request (tenant_id, department_id)")
    op.execute("CREATE INDEX ix_purchase_request_status ON procurement.purchase_request (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE procurement.purchase_request_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            purchase_request_id uuid NOT NULL,
            line_no integer NOT NULL,
            inventory_item_id uuid,
            description varchar(255) NOT NULL,
            uom_id uuid,
            quantity numeric(18,4) NOT NULL,
            estimated_unit_cost numeric(18,4) NOT NULL,
            tax_code_id uuid,
            needed_by date,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_request_line_request FOREIGN KEY (tenant_id, property_id, purchase_request_id)
                REFERENCES procurement.purchase_request (tenant_id, property_id, id),
            CONSTRAINT fk_request_line_item FOREIGN KEY (tenant_id, inventory_item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT fk_request_line_uom FOREIGN KEY (tenant_id, uom_id) REFERENCES inventory.uom (tenant_id, id),
            -- tax_code_id -> finance.tax_code is added with the finance schema.
            CONSTRAINT uq_request_line UNIQUE (tenant_id, purchase_request_id, line_no),
            CONSTRAINT ck_request_line_amounts CHECK (quantity > 0 AND estimated_unit_cost >= 0),
            CONSTRAINT ck_request_goods_line CHECK (inventory_item_id IS NULL OR uom_id IS NOT NULL)
        )
        """
    )
    op.execute("CREATE INDEX ix_request_line_request ON procurement.purchase_request_line (tenant_id, purchase_request_id)")
    op.execute("CREATE INDEX ix_request_line_item ON procurement.purchase_request_line (tenant_id, inventory_item_id)")

    op.execute(
        """
        CREATE TABLE procurement.purchase_approval (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            purchase_request_id uuid,
            purchase_order_id uuid,
            approver_id uuid NOT NULL REFERENCES identity."user" (id),
            step_no integer NOT NULL,
            decision varchar(20) NOT NULL DEFAULT 'pending',
            decided_at timestamptz,
            CONSTRAINT fk_approval_request FOREIGN KEY (tenant_id, property_id, purchase_request_id)
                REFERENCES procurement.purchase_request (tenant_id, property_id, id),
            -- purchase_order_id -> procurement.purchase_order is added with the purchase order table.
            CONSTRAINT ck_approval_target CHECK (
                (purchase_request_id IS NOT NULL AND purchase_order_id IS NULL)
                OR (purchase_request_id IS NULL AND purchase_order_id IS NOT NULL)
            ),
            CONSTRAINT ck_approval_decision CHECK (decision <> 'pending' OR decided_at IS NULL)
        )
        """
    )
    op.execute("CREATE INDEX ix_approval_request ON procurement.purchase_approval (tenant_id, purchase_request_id)")
    op.execute("CREATE INDEX ix_approval_order ON procurement.purchase_approval (tenant_id, purchase_order_id)")
    op.execute("CREATE INDEX ix_approval_approver ON procurement.purchase_approval (tenant_id, approver_id)")

    for table in ("supplier", "supplier_contact", "purchase_request", "purchase_request_line"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON procurement.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in ("supplier", "supplier_contact", "purchase_request", "purchase_request_line", "purchase_approval"):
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
    op.execute("ALTER TABLE inventory.batch DROP CONSTRAINT IF EXISTS fk_batch_supplier")
    for table in ("purchase_approval", "purchase_request_line", "purchase_request", "supplier_contact", "supplier"):
        op.execute(f"DROP TABLE IF EXISTS procurement.{table}")
    op.execute("DROP SCHEMA IF EXISTS procurement")
