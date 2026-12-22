"""Cash movements for POS shifts (paid in/out, drops, payouts).

Revision ID: 0043_pos_cash_movements
Revises: 0042_pos_foundation
Create Date: 2026-12-22
"""
from alembic import op

revision = "0043_pos_cash_movements"
down_revision = "0042_pos_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE pos.cash_movement (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            shift_id uuid NOT NULL,
            movement_type varchar(20) NOT NULL,
            amount numeric(18,4) NOT NULL,
            reason varchar(255) NOT NULL,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_pos_cash_movement_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_pos_cash_movement_type CHECK (movement_type IN ('in','out','drop','payout')),
            CONSTRAINT ck_pos_cash_movement_amount CHECK (amount > 0),
            CONSTRAINT fk_pos_cash_movement_shift FOREIGN KEY (tenant_id, shift_id)
                REFERENCES pos.shift (tenant_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_pos_cash_movement_shift ON pos.cash_movement (tenant_id, shift_id, created_at)")
    op.execute("ALTER TABLE pos.cash_movement ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE pos.cash_movement FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON pos.cash_movement
          USING (tenant_id = current_setting('app.tenant_id')::uuid)
          WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS pos.cash_movement")
