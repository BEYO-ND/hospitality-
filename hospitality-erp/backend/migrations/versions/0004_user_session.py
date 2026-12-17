"""Tenant-scoped server-side sessions (R-11).

Revision ID: 0004_user_session
Revises: 0003_identity_access
Create Date: 2026-12-17
"""
from alembic import op

revision = "0004_user_session"
down_revision = "0003_identity_access"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE identity.user_session (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            membership_id uuid NOT NULL,
            user_id uuid NOT NULL,
            refresh_token_hash varchar(255) NOT NULL,
            access_token_jti varchar(80),
            expires_at timestamptz NOT NULL,
            revoked_at timestamptz,
            last_seen_at timestamptz,
            ip_address varchar(64),
            user_agent varchar(255),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_user_session_membership FOREIGN KEY (tenant_id, membership_id, user_id)
                REFERENCES identity.tenant_membership (tenant_id, id, user_id),
            CONSTRAINT uq_session_refresh_token UNIQUE (refresh_token_hash),
            CONSTRAINT uq_session_jti UNIQUE (access_token_jti),
            CONSTRAINT ck_session_expiry CHECK (expires_at > created_at)
        )
        """
    )
    op.execute("CREATE INDEX ix_session_membership ON identity.user_session (tenant_id, membership_id)")
    op.execute("CREATE INDEX ix_session_user ON identity.user_session (tenant_id, user_id)")
    op.execute("CREATE INDEX ix_session_expiry ON identity.user_session (expires_at)")
    op.execute(
        """
        CREATE TRIGGER trg_user_session_updated_at
        BEFORE UPDATE ON identity.user_session
        FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
        """
    )
    op.execute("ALTER TABLE identity.user_session ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE identity.user_session FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON identity.user_session
          USING (tenant_id = current_setting('app.tenant_id')::uuid)
          WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS identity.user_session")
