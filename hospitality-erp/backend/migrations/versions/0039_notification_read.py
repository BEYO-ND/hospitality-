"""Add read state to notifications for the in-app inbox.

Revision ID: 0039_notification_read
Revises: 0038_module_taxonomy
Create Date: 2026-12-21
"""
from alembic import op

revision = "0039_notification_read"
down_revision = "0038_module_taxonomy"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE notifications.notification ADD COLUMN read_at timestamptz")


def downgrade() -> None:
    op.execute("ALTER TABLE notifications.notification DROP COLUMN IF EXISTS read_at")
