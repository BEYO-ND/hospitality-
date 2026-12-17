"""Make the platform audit log append-only.

Revision ID: 0035_audit_immutable
Revises: 0034_reporting
Create Date: 2026-12-17
"""
from alembic import op

revision = "0035_audit_immutable"
down_revision = "0034_reporting"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION audit.prevent_audit_change()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'audit log is append-only';
        END
        $$
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_platform_audit_log_immutable
        BEFORE UPDATE OR DELETE ON audit.platform_audit_log
        FOR EACH ROW EXECUTE FUNCTION audit.prevent_audit_change()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_platform_audit_log_immutable ON audit.platform_audit_log")
    op.execute("DROP FUNCTION IF EXISTS audit.prevent_audit_change()")
