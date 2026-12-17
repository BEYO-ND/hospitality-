"""Allow platform-scope audit inserts for active platform administrators.

Revision ID: 0037_audit_platform_scope
Revises: 0036_usage_metric_unique
Create Date: 2026-12-17
"""
from alembic import op

revision = "0037_audit_platform_scope"
down_revision = "0036_usage_metric_unique"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Platform actions are audited with tenant_id NULL (DB-15). The insert is allowed only
    # when the session carries app.user_id of an active platform administrator.
    # The tenant policy is made tolerant of a missing setting (fail closed, no error).
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON audit.platform_audit_log")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON audit.platform_audit_log
          USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)
          WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)
        """
    )
    op.execute(
        """
        CREATE POLICY platform_audit_insert ON audit.platform_audit_log
          FOR INSERT
          WITH CHECK (
            tenant_id IS NULL
            AND EXISTS (
              SELECT 1 FROM platform.platform_admin pa
              WHERE pa.user_id = current_setting('app.user_id', true)::uuid
                AND pa.status = 'active'
            )
          )
        """
    )
    # INSERT ... RETURNING also applies the SELECT policy, so platform admins need one.
    op.execute(
        """
        CREATE POLICY platform_audit_select ON audit.platform_audit_log
          FOR SELECT
          USING (
            tenant_id IS NULL
            AND EXISTS (
              SELECT 1 FROM platform.platform_admin pa
              WHERE pa.user_id = current_setting('app.user_id', true)::uuid
                AND pa.status = 'active'
            )
          )
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS platform_audit_select ON audit.platform_audit_log")
    op.execute("DROP POLICY IF EXISTS platform_audit_insert ON audit.platform_audit_log")
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON audit.platform_audit_log")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON audit.platform_audit_log
          USING (tenant_id = current_setting('app.tenant_id')::uuid)
          WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
        """
    )
