"""Notifications and audit log.

Revision ID: 0033_notifications_audit
Revises: 0032_integrations
Create Date: 2026-12-17
"""
from alembic import op

revision = "0033_notifications_audit"
down_revision = "0032_integrations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS notifications")
    op.execute("CREATE SCHEMA IF NOT EXISTS audit")

    op.execute(
        """
        CREATE TABLE notifications.notification_template (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(60) NOT NULL,
            name varchar(160) NOT NULL,
            channel varchar(20) NOT NULL,
            subject_template text NOT NULL,
            body_template text NOT NULL,
            is_active boolean NOT NULL DEFAULT true,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_notification_template_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_notification_template_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_notification_template_channel CHECK (channel IN ('email', 'sms'))
        )
        """
    )
    op.execute("CREATE INDEX ix_notification_template_code ON notifications.notification_template (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE notifications.notification (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            template_id uuid NOT NULL,
            event_id uuid,
            recipient_code varchar(160) NOT NULL,
            payload jsonb NOT NULL DEFAULT '{}'::jsonb,
            status varchar(20) NOT NULL DEFAULT 'draft',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_notification_template FOREIGN KEY (tenant_id, template_id) REFERENCES notifications.notification_template (tenant_id, id),
            CONSTRAINT fk_notification_event FOREIGN KEY (tenant_id, event_id) REFERENCES integrations.outbox_event (tenant_id, event_id),
            CONSTRAINT uq_notification_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_notification_status CHECK (status IN ('draft', 'queued', 'sent', 'failed', 'dead_letter'))
        )
        """
    )
    op.execute("CREATE INDEX ix_notification_template ON notifications.notification (tenant_id, template_id)")
    op.execute("CREATE INDEX ix_notification_event ON notifications.notification (tenant_id, event_id)")

    op.execute(
        """
        CREATE TABLE notifications.notification_delivery (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            notification_id uuid NOT NULL,
            channel varchar(20) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'pending',
            attempts integer NOT NULL DEFAULT 0,
            delivered_at timestamptz,
            error_reason text,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_delivery_notification FOREIGN KEY (tenant_id, notification_id) REFERENCES notifications.notification (tenant_id, id),
            CONSTRAINT uq_notification_delivery UNIQUE (tenant_id, notification_id, channel),
            CONSTRAINT uq_notification_delivery_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_notification_delivery_status CHECK (status IN ('pending', 'sent', 'failed', 'dead_letter')),
            CONSTRAINT ck_notification_delivery_attempts CHECK (attempts >= 0),
            CONSTRAINT ck_notification_delivery_dead_letter CHECK (status <> 'dead_letter' OR error_reason IS NOT NULL)
        )
        """
    )
    op.execute("CREATE INDEX ix_notification_delivery_notification ON notifications.notification_delivery (tenant_id, notification_id)")

    op.execute(
        """
        CREATE TABLE audit.platform_audit_log (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid,
            action_code varchar(120) NOT NULL,
            resource_type varchar(120),
            resource_id uuid,
            actor_id uuid REFERENCES identity."user" (id),
            performed_at timestamptz NOT NULL,
            result varchar(20) NOT NULL,
            details jsonb,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT ck_platform_audit_result CHECK (result IN ('success', 'failure'))
        )
        """
    )
    op.execute("CREATE INDEX ix_platform_audit_log_tenant ON audit.platform_audit_log (tenant_id)")
    op.execute("CREATE INDEX ix_platform_audit_log_actor ON audit.platform_audit_log (actor_id)")

    for table in ("notification_template", "notification", "notification_delivery"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON notifications.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in ("notification_template", "notification", "notification_delivery"):
        op.execute(f"ALTER TABLE notifications.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE notifications.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON notifications.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )

    # Audit rows are tenant-scoped or platform-scoped (tenant_id NULL). Tenant context
    # sees only its own rows; platform-scope rows require the future platform-admin context.
    op.execute("ALTER TABLE audit.platform_audit_log ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE audit.platform_audit_log FORCE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY tenant_isolation ON audit.platform_audit_log
          USING (tenant_id = current_setting('app.tenant_id')::uuid)
          WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS audit.platform_audit_log")
    for table in ("notification_delivery", "notification", "notification_template"):
        op.execute(f"DROP TABLE IF EXISTS notifications.{table}")
    op.execute("DROP SCHEMA IF EXISTS audit")
    op.execute("DROP SCHEMA IF EXISTS notifications")
