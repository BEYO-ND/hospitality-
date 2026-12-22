"""Indexes for hot query paths found by the FK/path audit.

Every index below backs a query the application actually runs; the audit
(`scripts/audit-fk-indexes.sh`) showed no covering index existed. The remaining
uncovered FKs are mostly created_by/approved_by columns that are rarely
filtered - indexes there would cost writes for no reads.

Revision ID: 0048_hot_path_indexes
Revises: 0047_pos_refund_lines
Create Date: 2026-12-23
"""
from alembic import op

revision = "0048_hot_path_indexes"
down_revision = "0047_pos_refund_lines"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Login and membership resolution: membership by (tenant, user).
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_membership_tenant_user "
        "ON identity.tenant_membership (tenant_id, user_id)"
    )
    # authenticate() loads the credential by user.
    op.execute("CREATE INDEX IF NOT EXISTS ix_user_credential_user ON identity.user_credential (user_id)")
    # Outbox dispatcher: due events only.
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_outbox_due "
        "ON integrations.outbox_event (tenant_id, next_attempt_at, created_at) "
        "WHERE status IN ('pending', 'failed')"
    )
    # Retrying failed webhook deliveries.
    op.execute("CREATE INDEX IF NOT EXISTS ix_webhook_delivery_status ON integrations.webhook_delivery (tenant_id, status)")
    # Newest-first audit listings per tenant.
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_platform_audit_log_tenant_time "
        "ON audit.platform_audit_log (tenant_id, performed_at DESC)"
    )


def downgrade() -> None:
    for qualified in (
        "audit.ix_platform_audit_log_tenant_time",
        "integrations.ix_webhook_delivery_status",
        "integrations.ix_outbox_due",
        "identity.ix_user_credential_user",
        "identity.ix_membership_tenant_user",
    ):
        op.execute(f"DROP INDEX IF EXISTS {qualified}")
