"""One billable usage metric per event type.

Revision ID: 0036_usage_metric_unique
Revises: 0035_audit_immutable
Create Date: 2026-12-17
"""
from alembic import op

revision = "0036_usage_metric_unique"
down_revision = "0035_audit_immutable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # A billable event type must map to exactly one metric, otherwise usage capture
    # would be ambiguous. Non-billable metrics are unconstrained.
    op.execute(
        "CREATE UNIQUE INDEX uq_usage_metric_event_type ON platform.usage_metric (event_type) WHERE is_billable"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS platform.uq_usage_metric_event_type")
