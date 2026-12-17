"""Generic sensitive-action approval table and the refund link.

Revision ID: 0028_identity_approval
Revises: 0027_hr_foundation
Create Date: 2026-12-17
"""
from alembic import op

revision = "0028_identity_approval"
down_revision = "0027_hr_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE identity.sensitive_action_approval (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            action_code varchar(120) NOT NULL,
            resource_type varchar(80) NOT NULL,
            resource_id uuid,
            requested_by uuid NOT NULL REFERENCES identity."user" (id),
            approved_by uuid REFERENCES identity."user" (id),
            status varchar(20) NOT NULL DEFAULT 'pending',
            requested_at timestamptz NOT NULL,
            decided_at timestamptz,
            notes text,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_approval_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_approval_status CHECK (status IN ('pending', 'approved', 'rejected', 'cancelled')),
            CONSTRAINT ck_approval_dates CHECK (decided_at IS NULL OR decided_at >= requested_at)
        )
        """
    )
    op.execute("CREATE INDEX ix_approval_tenant_status ON identity.sensitive_action_approval (tenant_id, status, requested_at)")
    op.execute("CREATE INDEX ix_approval_resource ON identity.sensitive_action_approval (tenant_id, resource_type, resource_id)")
    op.execute(
        """
        CREATE TRIGGER trg_sensitive_action_approval_updated_at
        BEFORE UPDATE ON identity.sensitive_action_approval
        FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
        """
    )
    op.execute("ALTER TABLE identity.sensitive_action_approval ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE identity.sensitive_action_approval FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON identity.sensitive_action_approval
          USING (tenant_id = current_setting('app.tenant_id')::uuid)
          WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
        """
    )

    op.execute("ALTER TABLE guests.refund NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE identity.sensitive_action_approval NO FORCE ROW LEVEL SECURITY")
    op.execute(
        "ALTER TABLE guests.refund ADD CONSTRAINT fk_refund_approval "
        "FOREIGN KEY (tenant_id, approval_id) REFERENCES identity.sensitive_action_approval (tenant_id, id)"
    )
    op.execute("ALTER TABLE guests.refund FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE identity.sensitive_action_approval FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.execute("ALTER TABLE guests.refund DROP CONSTRAINT IF EXISTS fk_refund_approval")
    op.execute("DROP TABLE IF EXISTS identity.sensitive_action_approval")
