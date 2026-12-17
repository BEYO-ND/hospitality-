"""Tenant invitations.

Revision ID: 0005_tenant_invitation
Revises: 0004_user_session
Create Date: 2026-12-17
"""
from alembic import op

revision = "0005_tenant_invitation"
down_revision = "0004_user_session"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE identity.tenant_invitation (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            email varchar(255) NOT NULL,
            initial_role_id uuid,
            status varchar(20) NOT NULL DEFAULT 'pending',
            token_hash varchar(255) NOT NULL,
            expires_at timestamptz NOT NULL,
            accepted_at timestamptz,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_tenant_invitation_role FOREIGN KEY (tenant_id, initial_role_id)
                REFERENCES identity.role (tenant_id, id),
            CONSTRAINT uq_invitation_token_hash UNIQUE (token_hash),
            CONSTRAINT ck_invitation_status CHECK (status IN ('pending', 'accepted', 'expired', 'revoked')),
            CONSTRAINT ck_invitation_expiry CHECK (expires_at > created_at)
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_invitation_pending ON identity.tenant_invitation (tenant_id, email) WHERE status = 'pending'"
    )
    op.execute("CREATE INDEX ix_invitation_tenant_status ON identity.tenant_invitation (tenant_id, status, created_at DESC)")
    op.execute("CREATE INDEX ix_invitation_email ON identity.tenant_invitation (email)")
    op.execute(
        """
        CREATE TRIGGER trg_tenant_invitation_updated_at
        BEFORE UPDATE ON identity.tenant_invitation
        FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
        """
    )
    op.execute("ALTER TABLE identity.tenant_invitation ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE identity.tenant_invitation FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON identity.tenant_invitation
          USING (tenant_id = current_setting('app.tenant_id')::uuid)
          WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS identity.tenant_invitation")
