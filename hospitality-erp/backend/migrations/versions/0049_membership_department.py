"""Department and job title on tenant memberships.

Revision ID: 0049_membership_department
Revises: 0048_hot_path_indexes
Create Date: 2026-12-23
"""
from alembic import op

revision = "0049_membership_department"
down_revision = "0048_hot_path_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE identity.tenant_membership ADD COLUMN department_id uuid")
    op.execute("ALTER TABLE identity.tenant_membership ADD COLUMN job_title varchar(120)")
    op.execute("CREATE INDEX ix_membership_department ON identity.tenant_membership (tenant_id, department_id)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS identity.ix_membership_department")
    op.execute("ALTER TABLE identity.tenant_membership DROP COLUMN IF EXISTS job_title")
    op.execute("ALTER TABLE identity.tenant_membership DROP COLUMN IF EXISTS department_id")
