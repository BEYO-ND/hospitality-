"""Track rotated refresh tokens so reuse can be detected.

Revision ID: 0041_refresh_token_history
Revises: 0040_optimistic_locking
Create Date: 2026-12-22
"""
from alembic import op

revision = "0041_refresh_token_history"
down_revision = "0040_optimistic_locking"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE identity.user_session "
        "ADD COLUMN refresh_token_history jsonb NOT NULL DEFAULT '[]'::jsonb"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE identity.user_session DROP COLUMN IF EXISTS refresh_token_history")
