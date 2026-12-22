"""Line-level refunds that reference the original receipt.

Revision ID: 0047_pos_refund_lines
Revises: 0046_pos_terminal_warehouse
Create Date: 2026-12-23
"""
from alembic import op

revision = "0047_pos_refund_lines"
down_revision = "0046_pos_terminal_warehouse"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE pos.receipt ADD CONSTRAINT uq_pos_receipt_tenant_id UNIQUE (tenant_id, id)")
    op.execute("ALTER TABLE pos.refund ADD COLUMN receipt_id uuid")
    # NOT VALID: adding a validated FK to an RLS-forced table cannot scan it without a tenant context.
    op.execute(
        "ALTER TABLE pos.refund ADD CONSTRAINT fk_pos_refund_receipt "
        "FOREIGN KEY (tenant_id, receipt_id) REFERENCES pos.receipt (tenant_id, id) NOT VALID"
    )
    op.execute(
        """
        CREATE TABLE pos.refund_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            refund_id uuid NOT NULL,
            sale_line_id uuid NOT NULL,
            quantity numeric(18,4) NOT NULL,
            amount numeric(18,4) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_pos_refund_line UNIQUE (tenant_id, refund_id, sale_line_id),
            CONSTRAINT ck_pos_refund_line_amounts CHECK (quantity > 0 AND amount >= 0),
            CONSTRAINT fk_pos_refund_line_refund FOREIGN KEY (tenant_id, refund_id)
                REFERENCES pos.refund (tenant_id, id),
            CONSTRAINT fk_pos_refund_line_sale_line FOREIGN KEY (tenant_id, sale_line_id)
                REFERENCES pos.sale_line (tenant_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_pos_refund_line_refund ON pos.refund_line (tenant_id, refund_id)")
    op.execute("CREATE INDEX ix_pos_refund_line_sale_line ON pos.refund_line (tenant_id, sale_line_id)")
    op.execute("ALTER TABLE pos.refund_line ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE pos.refund_line FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON pos.refund_line
          USING (tenant_id = current_setting('app.tenant_id')::uuid)
          WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS pos.refund_line")
    op.execute("ALTER TABLE pos.refund DROP CONSTRAINT IF EXISTS fk_pos_refund_receipt")
    op.execute("ALTER TABLE pos.refund DROP COLUMN IF EXISTS receipt_id")
    op.execute("ALTER TABLE pos.receipt DROP CONSTRAINT IF EXISTS uq_pos_receipt_tenant_id")
