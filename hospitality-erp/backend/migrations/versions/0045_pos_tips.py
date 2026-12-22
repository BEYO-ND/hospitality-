"""Tip and service-charge distribution on POS sales.

Revision ID: 0045_pos_tips
Revises: 0044_pos_tax_inclusive
Create Date: 2026-12-23
"""
from alembic import op

revision = "0045_pos_tips"
down_revision = "0044_pos_tax_inclusive"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE pos.sale ADD COLUMN tip_distribution varchar(30) NOT NULL DEFAULT 'pooled'")
    op.execute("ALTER TABLE pos.sale ADD COLUMN service_charge_distribution varchar(30) NOT NULL DEFAULT 'house'")
    op.execute(
        "ALTER TABLE pos.sale ADD CONSTRAINT ck_pos_sale_tip_distribution "
        "CHECK (tip_distribution IN ('pooled','individual'))"
    )
    op.execute(
        "ALTER TABLE pos.sale ADD CONSTRAINT ck_pos_sale_service_distribution "
        "CHECK (service_charge_distribution IN ('house','staff'))"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE pos.sale DROP CONSTRAINT IF EXISTS ck_pos_sale_service_distribution")
    op.execute("ALTER TABLE pos.sale DROP CONSTRAINT IF EXISTS ck_pos_sale_tip_distribution")
    op.execute("ALTER TABLE pos.sale DROP COLUMN IF EXISTS service_charge_distribution")
    op.execute("ALTER TABLE pos.sale DROP COLUMN IF EXISTS tip_distribution")
