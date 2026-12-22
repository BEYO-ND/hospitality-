"""Point of Sale foundation: terminals, shifts, sales, payments, refunds and receipts.

Revision ID: 0042_pos_foundation
Revises: 0041_refresh_token_history
Create Date: 2026-12-22
"""
from alembic import op

revision = "0042_pos_foundation"
down_revision = "0041_refresh_token_history"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS pos")

    op.execute(
        """
CREATE TABLE pos.terminal (
	id UUID DEFAULT gen_random_uuid() NOT NULL, 
	tenant_id UUID NOT NULL, 
	property_id UUID NOT NULL, 
	outlet_id UUID, 
	code VARCHAR(40) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	location_note VARCHAR(160), 
	device_key VARCHAR(120), 
	status VARCHAR(20) DEFAULT 'active' NOT NULL, 
	created_by UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_pos_terminal_code UNIQUE (tenant_id, code), 
	CONSTRAINT uq_pos_terminal_device UNIQUE (tenant_id, device_key), 
	CONSTRAINT uq_pos_terminal_tenant_id UNIQUE (tenant_id, id), 
	CONSTRAINT uq_pos_terminal_scope_id UNIQUE (tenant_id, property_id, id), 
	CONSTRAINT ck_pos_terminal_status CHECK (status IN ('active','inactive','maintenance')), 
	FOREIGN KEY(tenant_id) REFERENCES tenancy.tenant (id), 
	FOREIGN KEY(created_by) REFERENCES identity."user" (id)
)
        """
    )
    op.execute(
        """
CREATE INDEX ix_pos_terminal_property ON pos.terminal (tenant_id, property_id)
        """
    )
    op.execute(
        """
CREATE INDEX ix_pos_terminal_outlet ON pos.terminal (tenant_id, outlet_id)
        """
    )
    op.execute(
        """
CREATE TABLE pos.shift (
	id UUID DEFAULT gen_random_uuid() NOT NULL, 
	tenant_id UUID NOT NULL, 
	terminal_id UUID NOT NULL, 
	status VARCHAR(20) DEFAULT 'open' NOT NULL, 
	opened_by UUID NOT NULL, 
	opened_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	closed_by UUID, 
	closed_at TIMESTAMP WITH TIME ZONE, 
	opening_float NUMERIC(18, 4) DEFAULT 0 NOT NULL, 
	expected_cash NUMERIC(18, 4) DEFAULT 0 NOT NULL, 
	counted_cash NUMERIC(18, 4), 
	cash_variance NUMERIC(18, 4), 
	notes TEXT, 
	created_by UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_pos_shift_tenant_id UNIQUE (tenant_id, id), 
	CONSTRAINT ck_pos_shift_status CHECK (status IN ('open','closed')), 
	CONSTRAINT ck_pos_shift_amounts CHECK (opening_float >= 0 AND expected_cash >= 0 AND (counted_cash IS NULL OR counted_cash >= 0)), 
	CONSTRAINT ck_pos_shift_closed CHECK (status <> 'closed' OR (closed_at IS NOT NULL AND counted_cash IS NOT NULL)), 
	CONSTRAINT fk_pos_shift_terminal FOREIGN KEY(tenant_id, terminal_id) REFERENCES pos.terminal (tenant_id, id), 
	FOREIGN KEY(tenant_id) REFERENCES tenancy.tenant (id), 
	FOREIGN KEY(opened_by) REFERENCES identity."user" (id), 
	FOREIGN KEY(closed_by) REFERENCES identity."user" (id), 
	FOREIGN KEY(created_by) REFERENCES identity."user" (id)
)
        """
    )
    op.execute(
        """
CREATE INDEX ix_pos_shift_terminal ON pos.shift (tenant_id, terminal_id, opened_at)
        """
    )
    op.execute(
        """
CREATE TABLE pos.sale (
	id UUID DEFAULT gen_random_uuid() NOT NULL, 
	tenant_id UUID NOT NULL, 
	property_id UUID NOT NULL, 
	terminal_id UUID NOT NULL, 
	shift_id UUID NOT NULL, 
	sale_number VARCHAR(40) NOT NULL, 
	sale_type VARCHAR(30) DEFAULT 'walk_in' NOT NULL, 
	status VARCHAR(20) DEFAULT 'held' NOT NULL, 
	currency_code VARCHAR(3) DEFAULT 'EUR' NOT NULL, 
	guest_folio_id UUID, 
	reservation_id UUID, 
	subtotal_amount NUMERIC(18, 4) DEFAULT 0 NOT NULL, 
	discount_amount NUMERIC(18, 4) DEFAULT 0 NOT NULL, 
	tax_amount NUMERIC(18, 4) DEFAULT 0 NOT NULL, 
	service_charge_amount NUMERIC(18, 4) DEFAULT 0 NOT NULL, 
	tip_amount NUMERIC(18, 4) DEFAULT 0 NOT NULL, 
	total_amount NUMERIC(18, 4) DEFAULT 0 NOT NULL, 
	held_at TIMESTAMP WITH TIME ZONE, 
	completed_at TIMESTAMP WITH TIME ZONE, 
	voided_at TIMESTAMP WITH TIME ZONE, 
	correlation_id UUID, 
	created_by UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_pos_sale_number UNIQUE (tenant_id, sale_number), 
	CONSTRAINT uq_pos_sale_tenant_id UNIQUE (tenant_id, id), 
	CONSTRAINT uq_pos_sale_scope_id UNIQUE (tenant_id, property_id, id), 
	CONSTRAINT ck_pos_sale_status CHECK (status IN ('held','completed','voided','refunded')), 
	CONSTRAINT ck_pos_sale_amounts CHECK (subtotal_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND service_charge_amount >= 0 AND tip_amount >= 0 AND total_amount >= 0), 
	CONSTRAINT ck_pos_sale_completed CHECK (status <> 'completed' OR completed_at IS NOT NULL), 
	CONSTRAINT ck_pos_sale_held CHECK (status <> 'held' OR held_at IS NOT NULL), 
	CONSTRAINT fk_pos_sale_terminal FOREIGN KEY(tenant_id, terminal_id) REFERENCES pos.terminal (tenant_id, id), 
	CONSTRAINT fk_pos_sale_shift FOREIGN KEY(tenant_id, shift_id) REFERENCES pos.shift (tenant_id, id), 
	CONSTRAINT fk_pos_sale_folio FOREIGN KEY(tenant_id, property_id, guest_folio_id) REFERENCES guests.folio (tenant_id, property_id, id), 
	CONSTRAINT fk_pos_sale_reservation FOREIGN KEY(tenant_id, reservation_id) REFERENCES pms.reservation (tenant_id, id), 
	FOREIGN KEY(tenant_id) REFERENCES tenancy.tenant (id), 
	FOREIGN KEY(created_by) REFERENCES identity."user" (id)
)
        """
    )
    op.execute(
        """
CREATE INDEX ix_pos_sale_terminal ON pos.sale (tenant_id, terminal_id, created_at)
        """
    )
    op.execute(
        """
CREATE INDEX ix_pos_sale_status ON pos.sale (tenant_id, status)
        """
    )
    op.execute(
        """
CREATE INDEX ix_pos_sale_shift ON pos.sale (tenant_id, shift_id)
        """
    )
    op.execute(
        """
CREATE INDEX ix_pos_sale_folio ON pos.sale (tenant_id, guest_folio_id)
        """
    )
    op.execute(
        """
CREATE TABLE pos.sale_line (
	id UUID DEFAULT gen_random_uuid() NOT NULL, 
	tenant_id UUID NOT NULL, 
	sale_id UUID NOT NULL, 
	line_no INTEGER NOT NULL, 
	idempotency_key VARCHAR(120) NOT NULL, 
	menu_item_id UUID, 
	inventory_item_id UUID, 
	description VARCHAR(255) NOT NULL, 
	quantity NUMERIC(18, 4) NOT NULL, 
	unit_price NUMERIC(18, 4) NOT NULL, 
	discount_amount NUMERIC(18, 4) DEFAULT 0 NOT NULL, 
	tax_amount NUMERIC(18, 4) DEFAULT 0 NOT NULL, 
	line_total NUMERIC(18, 4) NOT NULL, 
	status VARCHAR(20) DEFAULT 'active' NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_pos_sale_line_no UNIQUE (tenant_id, sale_id, line_no), 
	CONSTRAINT uq_pos_sale_line_idempotency UNIQUE (tenant_id, sale_id, idempotency_key), 
	CONSTRAINT uq_pos_sale_line_tenant_id UNIQUE (tenant_id, id), 
	CONSTRAINT ck_pos_sale_line_amounts CHECK (quantity > 0 AND unit_price >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND line_total >= 0), 
	CONSTRAINT ck_pos_sale_line_status CHECK (status IN ('active','voided')), 
	CONSTRAINT fk_pos_sale_line_sale FOREIGN KEY(tenant_id, sale_id) REFERENCES pos.sale (tenant_id, id), 
	CONSTRAINT fk_pos_sale_line_menu_item FOREIGN KEY(tenant_id, menu_item_id) REFERENCES restaurant.menu_item (tenant_id, id), 
	FOREIGN KEY(tenant_id) REFERENCES tenancy.tenant (id)
)
        """
    )
    op.execute(
        """
CREATE INDEX ix_pos_sale_line_sale ON pos.sale_line (tenant_id, sale_id, line_no)
        """
    )
    op.execute(
        """
CREATE TABLE pos.payment (
	id UUID DEFAULT gen_random_uuid() NOT NULL, 
	tenant_id UUID NOT NULL, 
	sale_id UUID NOT NULL, 
	payment_seq INTEGER NOT NULL, 
	method VARCHAR(30) NOT NULL, 
	amount NUMERIC(18, 4) NOT NULL, 
	reference VARCHAR(120), 
	status VARCHAR(20) DEFAULT 'captured' NOT NULL, 
	idempotency_key VARCHAR(120) NOT NULL, 
	paid_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	created_by UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_pos_payment_seq UNIQUE (tenant_id, sale_id, payment_seq), 
	CONSTRAINT uq_pos_payment_idempotency UNIQUE (tenant_id, sale_id, idempotency_key), 
	CONSTRAINT uq_pos_payment_tenant_id UNIQUE (tenant_id, id), 
	CONSTRAINT ck_pos_payment_amount CHECK (amount > 0), 
	CONSTRAINT ck_pos_payment_method CHECK (method IN ('cash','card','room_charge','wallet','other')), 
	CONSTRAINT ck_pos_payment_status CHECK (status IN ('pending','captured','voided','refunded')), 
	CONSTRAINT fk_pos_payment_sale FOREIGN KEY(tenant_id, sale_id) REFERENCES pos.sale (tenant_id, id), 
	FOREIGN KEY(tenant_id) REFERENCES tenancy.tenant (id), 
	FOREIGN KEY(created_by) REFERENCES identity."user" (id)
)
        """
    )
    op.execute(
        """
CREATE INDEX ix_pos_payment_sale ON pos.payment (tenant_id, sale_id)
        """
    )
    op.execute(
        """
CREATE TABLE pos.receipt (
	id UUID DEFAULT gen_random_uuid() NOT NULL, 
	tenant_id UUID NOT NULL, 
	sale_id UUID NOT NULL, 
	receipt_number VARCHAR(40) NOT NULL, 
	issued_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	printed_count INTEGER DEFAULT 0 NOT NULL, 
	document_ref VARCHAR(255), 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_pos_receipt_sale UNIQUE (tenant_id, sale_id), 
	CONSTRAINT uq_pos_receipt_number UNIQUE (tenant_id, receipt_number), 
	CONSTRAINT ck_pos_receipt_printed CHECK (printed_count >= 0), 
	CONSTRAINT fk_pos_receipt_sale FOREIGN KEY(tenant_id, sale_id) REFERENCES pos.sale (tenant_id, id), 
	FOREIGN KEY(tenant_id) REFERENCES tenancy.tenant (id)
)
        """
    )
    op.execute(
        """
CREATE TABLE pos.refund (
	id UUID DEFAULT gen_random_uuid() NOT NULL, 
	tenant_id UUID NOT NULL, 
	sale_id UUID NOT NULL, 
	payment_id UUID, 
	reason TEXT NOT NULL, 
	amount NUMERIC(18, 4) NOT NULL, 
	status VARCHAR(20) DEFAULT 'pending' NOT NULL, 
	approved_by UUID, 
	processed_at TIMESTAMP WITH TIME ZONE, 
	created_by UUID NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_pos_refund_tenant_id UNIQUE (tenant_id, id), 
	CONSTRAINT ck_pos_refund_amount CHECK (amount > 0), 
	CONSTRAINT ck_pos_refund_status CHECK (status IN ('pending','approved','rejected','processed')), 
	CONSTRAINT ck_pos_refund_processed CHECK (status <> 'processed' OR processed_at IS NOT NULL), 
	CONSTRAINT fk_pos_refund_sale FOREIGN KEY(tenant_id, sale_id) REFERENCES pos.sale (tenant_id, id), 
	CONSTRAINT fk_pos_refund_payment FOREIGN KEY(tenant_id, payment_id) REFERENCES pos.payment (tenant_id, id), 
	FOREIGN KEY(tenant_id) REFERENCES tenancy.tenant (id), 
	FOREIGN KEY(approved_by) REFERENCES identity."user" (id), 
	FOREIGN KEY(created_by) REFERENCES identity."user" (id)
)
        """
    )
    op.execute(
        """
CREATE INDEX ix_pos_refund_sale ON pos.refund (tenant_id, sale_id)
        """
    )
    op.execute(
        """
CREATE TABLE pos.held_sale (
	id UUID DEFAULT gen_random_uuid() NOT NULL, 
	tenant_id UUID NOT NULL, 
	sale_id UUID NOT NULL, 
	terminal_id UUID NOT NULL, 
	label VARCHAR(80) NOT NULL, 
	note TEXT, 
	held_by UUID NOT NULL, 
	held_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	resumed_at TIMESTAMP WITH TIME ZONE, 
	expires_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_pos_held_sale UNIQUE (tenant_id, sale_id), 
	CONSTRAINT uq_pos_held_sale_label UNIQUE (tenant_id, terminal_id, label), 
	CONSTRAINT ck_pos_held_sale_expiry CHECK (expires_at IS NULL OR expires_at > held_at), 
	CONSTRAINT fk_pos_held_sale_sale FOREIGN KEY(tenant_id, sale_id) REFERENCES pos.sale (tenant_id, id), 
	CONSTRAINT fk_pos_held_sale_terminal FOREIGN KEY(tenant_id, terminal_id) REFERENCES pos.terminal (tenant_id, id), 
	FOREIGN KEY(tenant_id) REFERENCES tenancy.tenant (id), 
	FOREIGN KEY(held_by) REFERENCES identity."user" (id)
)
        """
    )
    op.execute(
        """
CREATE INDEX ix_pos_held_sale_terminal ON pos.held_sale (tenant_id, terminal_id, held_at)
        """
    )

    # At most one open drawer per terminal.
    op.execute(
        "CREATE UNIQUE INDEX uq_pos_shift_one_open ON pos.shift (tenant_id, terminal_id) WHERE status = 'open'"
    )

    for table in ("terminal", "shift", "sale", "sale_line", "payment", "refund"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON pos.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in (
        "terminal",
        "shift",
        "sale",
        "sale_line",
        "payment",
        "receipt",
        "refund",
        "held_sale",
    ):
        op.execute(f"ALTER TABLE pos.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE pos.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON pos.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in ('held_sale', 'refund', 'receipt', 'payment', 'sale_line', 'sale', 'shift', 'terminal'):
        op.execute(f"DROP TABLE IF EXISTS pos.{table}")
