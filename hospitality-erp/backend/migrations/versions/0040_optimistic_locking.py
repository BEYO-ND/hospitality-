"""Add optimistic-locking version counters to editable business records.

Revision ID: 0040_optimistic_locking
Revises: 0039_notification_read
Create Date: 2026-12-22
"""
from alembic import op

revision = "0040_optimistic_locking"
down_revision = "0039_notification_read"
branch_labels = None
depends_on = None

_TABLES = (
    ("tenancy", "tenant"),
    ("tenancy", "tenant_setting"),
    ("identity", "tenant_membership"),
    ("platform", "platform_admin"),
    ("pms", "reservation"),
)


def upgrade() -> None:
    for schema, table in _TABLES:
        op.execute(f"ALTER TABLE {schema}.{table} ADD COLUMN version integer NOT NULL DEFAULT 1")


def downgrade() -> None:
    for schema, table in _TABLES:
        op.execute(f"ALTER TABLE {schema}.{table} DROP COLUMN IF EXISTS version")
