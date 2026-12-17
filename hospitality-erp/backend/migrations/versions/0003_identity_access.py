"""Identity access: memberships, roles, permissions, grants.

Revision ID: 0003_identity_access
Revises: 0002_identity
Create Date: 2026-12-17
"""
from alembic import op

revision = "0003_identity_access"
down_revision = "0002_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE identity.tenant_membership (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            user_id uuid NOT NULL REFERENCES identity."user" (id),
            status varchar(20) NOT NULL DEFAULT 'invited',
            joined_at timestamptz,
            invited_by uuid REFERENCES identity."user" (id),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_membership UNIQUE (tenant_id, user_id),
            CONSTRAINT uq_membership_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_membership_scope_id UNIQUE (tenant_id, id, user_id),
            CONSTRAINT ck_membership_status CHECK (status IN ('invited', 'active', 'suspended', 'removed'))
        )
        """
    )
    op.execute("CREATE INDEX ix_membership_user ON identity.tenant_membership (user_id)")
    op.execute("CREATE INDEX ix_membership_tenant_status ON identity.tenant_membership (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE identity.role (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(60) NOT NULL,
            name varchar(120) NOT NULL,
            description text,
            is_system boolean NOT NULL DEFAULT false,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_role_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_role_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_role_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_role_tenant ON identity.role (tenant_id, status)")
    op.execute("CREATE INDEX ix_role_code ON identity.role (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE identity.permission (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            code varchar(120) NOT NULL,
            module_code varchar(40) NOT NULL,
            description text,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_permission_code UNIQUE (code)
        )
        """
    )
    # FK module_code -> platform.module(code) is added with the platform catalog migration.
    op.execute("CREATE INDEX ix_permission_module ON identity.permission (module_code)")

    op.execute(
        """
        CREATE TABLE identity.role_permission (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            role_id uuid NOT NULL,
            permission_id uuid NOT NULL REFERENCES identity.permission (id),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_role_permission_role FOREIGN KEY (tenant_id, role_id) REFERENCES identity.role (tenant_id, id),
            CONSTRAINT uq_role_permission UNIQUE (tenant_id, role_id, permission_id)
        )
        """
    )
    op.execute("CREATE INDEX ix_role_permission_role ON identity.role_permission (tenant_id, role_id)")
    op.execute("CREATE INDEX ix_role_permission_permission ON identity.role_permission (tenant_id, permission_id)")

    op.execute(
        """
        CREATE TABLE identity.tenant_membership_role (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            membership_id uuid NOT NULL,
            role_id uuid NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            assigned_by uuid NOT NULL REFERENCES identity."user" (id),
            assigned_at timestamptz NOT NULL,
            revoked_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_membership_role_membership FOREIGN KEY (tenant_id, membership_id) REFERENCES identity.tenant_membership (tenant_id, id),
            CONSTRAINT fk_membership_role_role FOREIGN KEY (tenant_id, role_id) REFERENCES identity.role (tenant_id, id),
            CONSTRAINT uq_membership_role UNIQUE (tenant_id, membership_id, role_id),
            CONSTRAINT ck_membership_role_status CHECK (status IN ('active', 'inactive')),
            CONSTRAINT ck_membership_role_revocation CHECK (status = 'inactive' OR revoked_at IS NULL)
        )
        """
    )
    op.execute("CREATE INDEX ix_membership_role_membership ON identity.tenant_membership_role (tenant_id, membership_id)")
    op.execute("CREATE INDEX ix_membership_role_role ON identity.tenant_membership_role (tenant_id, role_id)")

    for table in ("tenant_membership", "role", "permission", "tenant_membership_role"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON identity.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    # DB-00 section 4: tenant-owned tables are protected by forced RLS.
    for table in ("tenant_membership", "role", "role_permission", "tenant_membership_role"):
        op.execute(f"ALTER TABLE identity.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE identity.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON identity.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in ("tenant_membership_role", "role_permission", "permission", "role", "tenant_membership"):
        op.execute(f"DROP TABLE IF EXISTS identity.{table}")
