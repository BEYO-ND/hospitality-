"""Warehouse used by POS terminals to issue sold stock.

Revision ID: 0046_pos_terminal_warehouse
Revises: 0045_pos_tips
Create Date: 2026-12-23
"""
from alembic import op

revision = "0046_pos_terminal_warehouse"
down_revision = "0045_pos_tips"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE pos.terminal ADD COLUMN inventory_warehouse_id uuid")
    op.execute(
        "ALTER TABLE pos.terminal ADD CONSTRAINT fk_pos_terminal_warehouse "
        "FOREIGN KEY (tenant_id, property_id, inventory_warehouse_id) "
        "REFERENCES inventory.warehouse (tenant_id, property_id, id) NOT VALID"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE pos.terminal DROP CONSTRAINT IF EXISTS fk_pos_terminal_warehouse")
    op.execute("ALTER TABLE pos.terminal DROP COLUMN IF EXISTS inventory_warehouse_id")
