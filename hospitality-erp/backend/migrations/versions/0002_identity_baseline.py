"""Identity baseline: global user and credential.

Revision ID: 0002_identity
Revises: 0001_tenancy
Create Date: 2026-12-17
"""
from alembic import op

revision = "0002_identity"
down_revision = "0001_tenancy"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS identity")

    op.execute(
        """
        CREATE TABLE identity."user" (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            email varchar(255) NOT NULL,
            display_name varchar(160) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            email_verified_at timestamptz,
            last_login_at timestamptz,
            timezone varchar(80) NOT NULL DEFAULT 'UTC',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT ck_user_status CHECK (status IN ('active', 'suspended', 'locked', 'deactivated'))
        )
        """
    )
    op.execute("CREATE UNIQUE INDEX uq_user_email ON identity.\"user\" (lower(email))")
    op.execute("CREATE INDEX ix_user_status ON identity.\"user\" (status)")

    op.execute(
        """
        CREATE TABLE identity.user_credential (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id uuid NOT NULL REFERENCES identity."user" (id),
            password_hash varchar(255) NOT NULL,
            password_changed_at timestamptz NOT NULL,
            must_change_password boolean NOT NULL DEFAULT false,
            failed_attempts integer NOT NULL DEFAULT 0,
            locked_until timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_user_credential_user UNIQUE (user_id),
            CONSTRAINT ck_credential_failed_attempts CHECK (failed_attempts >= 0)
        )
        """
    )

    for table in ("user", "user_credential"):
        name = table if table != "user" else '"user"'
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON identity.{name}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS identity.user_credential")
    op.execute('DROP TABLE IF EXISTS identity."user"')
    op.execute("DROP SCHEMA IF EXISTS identity")
