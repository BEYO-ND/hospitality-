"""Tax-inclusive pricing flag for POS sales.

Revision ID: 0044_pos_tax_inclusive
Revises: 0043_pos_cash_movements
Create Date: 2026-12-23
"""
from alembic import op

revision = "0044_pos_tax_inclusive"
down_revision = "0043_pos_cash_movements"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE pos.sale ADD COLUMN tax_inclusive boolean NOT NULL DEFAULT false")


def downgrade() -> None:
    op.execute("ALTER TABLE pos.sale DROP COLUMN IF EXISTS tax_inclusive")
