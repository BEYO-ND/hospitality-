"""Integrations: outbox, webhooks, logs and background jobs.

Revision ID: 0032_integrations
Revises: 0031_maintenance_assets
Create Date: 2026-12-17
"""
from alembic import op

revision = "0032_integrations"
down_revision = "0031_maintenance_assets"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS integrations")

    op.execute(
        """
        CREATE TABLE integrations.outbox_event (
            event_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            event_type varchar(120) NOT NULL,
            event_version integer NOT NULL DEFAULT 1,
            property_id uuid,
            occurred_at timestamptz NOT NULL,
            aggregate_type varchar(80) NOT NULL,
            aggregate_id uuid NOT NULL,
            correlation_id uuid,
            payload jsonb NOT NULL DEFAULT '{}'::jsonb,
            status varchar(20) NOT NULL DEFAULT 'pending',
            published_at timestamptz,
            attempts integer NOT NULL DEFAULT 0,
            next_attempt_at timestamptz,
            dead_letter_reason text,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_outbox_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT uq_outbox_event UNIQUE (tenant_id, event_id),
            CONSTRAINT ck_outbox_event_version CHECK (event_version > 0),
            CONSTRAINT ck_outbox_event_attempts CHECK (attempts >= 0),
            CONSTRAINT ck_outbox_event_status CHECK (status IN ('pending', 'published', 'failed', 'dead_letter')),
            CONSTRAINT ck_outbox_event_published CHECK (status <> 'published' OR published_at IS NOT NULL),
            CONSTRAINT ck_outbox_event_dead_letter CHECK (status <> 'dead_letter' OR dead_letter_reason IS NOT NULL),
            CONSTRAINT ck_outbox_event_retry CHECK (status <> 'failed' OR next_attempt_at IS NOT NULL)
        )
        """
    )
    op.execute("CREATE INDEX ix_outbox_event_tenant ON integrations.outbox_event (tenant_id)")
    op.execute("CREATE INDEX ix_outbox_event_status ON integrations.outbox_event (tenant_id, status)")
    op.execute("CREATE INDEX ix_outbox_event_property ON integrations.outbox_event (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_outbox_event_attempts ON integrations.outbox_event (tenant_id, attempts)")

    op.execute(
        """
        CREATE TABLE integrations.outbox_dead_letter (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            event_id uuid NOT NULL,
            tenant_id uuid NOT NULL,
            reason text NOT NULL,
            dead_lettered_at timestamptz NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_dead_letter_event FOREIGN KEY (tenant_id, event_id) REFERENCES integrations.outbox_event (tenant_id, event_id),
            CONSTRAINT uq_outbox_dead_letter_event UNIQUE (tenant_id, event_id),
            CONSTRAINT uq_outbox_dead_letter_tenant_id UNIQUE (tenant_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_outbox_dead_letter_event ON integrations.outbox_dead_letter (tenant_id, event_id)")

    op.execute(
        """
        CREATE TABLE integrations.integration_connection (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            provider varchar(60) NOT NULL,
            name varchar(160) NOT NULL,
            is_active boolean NOT NULL DEFAULT true,
            config jsonb NOT NULL DEFAULT '{}'::jsonb,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_integration_connection UNIQUE (tenant_id, provider, name),
            CONSTRAINT uq_integration_connection_tenant_id UNIQUE (tenant_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_integration_connection_tenant ON integrations.integration_connection (tenant_id, provider)")

    op.execute(
        """
        CREATE TABLE integrations.webhook_endpoint (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            integration_connection_id uuid NOT NULL,
            endpoint_url varchar(500) NOT NULL,
            secret_ref varchar(255) NOT NULL,
            is_active boolean NOT NULL DEFAULT true,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_webhook_endpoint_connection FOREIGN KEY (tenant_id, integration_connection_id) REFERENCES integrations.integration_connection (tenant_id, id),
            CONSTRAINT uq_webhook_endpoint_url UNIQUE (tenant_id, endpoint_url),
            CONSTRAINT uq_webhook_endpoint_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_webhook_endpoint_secret CHECK (secret_ref <> '')
        )
        """
    )
    op.execute("CREATE INDEX ix_webhook_endpoint_connection ON integrations.webhook_endpoint (tenant_id, integration_connection_id)")
    op.execute("CREATE INDEX ix_webhook_endpoint_active ON integrations.webhook_endpoint (tenant_id, is_active)")

    op.execute(
        """
        CREATE TABLE integrations.webhook_delivery (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            event_id uuid NOT NULL,
            endpoint_id uuid NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'pending',
            attempts integer NOT NULL DEFAULT 0,
            last_attempt_at timestamptz,
            response_status_code integer,
            response_body text,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_webhook_delivery_event FOREIGN KEY (tenant_id, event_id) REFERENCES integrations.outbox_event (tenant_id, event_id),
            CONSTRAINT fk_webhook_delivery_endpoint FOREIGN KEY (tenant_id, endpoint_id) REFERENCES integrations.webhook_endpoint (tenant_id, id),
            CONSTRAINT uq_webhook_delivery UNIQUE (tenant_id, event_id, endpoint_id),
            CONSTRAINT uq_webhook_delivery_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_webhook_delivery_status CHECK (status IN ('pending', 'succeeded', 'failed')),
            CONSTRAINT ck_webhook_delivery_attempts CHECK (attempts >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_webhook_delivery_event ON integrations.webhook_delivery (tenant_id, event_id)")
    op.execute("CREATE INDEX ix_webhook_delivery_endpoint ON integrations.webhook_delivery (tenant_id, endpoint_id)")

    op.execute(
        """
        CREATE TABLE integrations.integration_log (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            integration_connection_id uuid NOT NULL,
            action varchar(120) NOT NULL,
            target_type varchar(80),
            target_id uuid,
            status varchar(20) NOT NULL,
            message text NOT NULL,
            occurred_at timestamptz NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_integration_log_connection FOREIGN KEY (tenant_id, integration_connection_id) REFERENCES integrations.integration_connection (tenant_id, id),
            CONSTRAINT uq_integration_log UNIQUE (tenant_id, integration_connection_id, action, occurred_at),
            CONSTRAINT uq_integration_log_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_integration_log_status CHECK (status IN ('success', 'failure')),
            CONSTRAINT ck_integration_log_target CHECK (target_type IS NULL OR target_id IS NOT NULL)
        )
        """
    )
    op.execute("CREATE INDEX ix_integration_log_connection ON integrations.integration_log (tenant_id, integration_connection_id)")

    op.execute(
        """
        CREATE TABLE integrations.background_job (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            job_type varchar(80) NOT NULL,
            schedule varchar(160) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            last_run_at timestamptz,
            next_run_at timestamptz,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_background_job UNIQUE (tenant_id, job_type),
            CONSTRAINT uq_background_job_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_background_job_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_background_job_tenant ON integrations.background_job (tenant_id, status)")

    for table in (
        "outbox_event",
        "integration_connection",
        "webhook_endpoint",
        "webhook_delivery",
        "background_job",
    ):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON integrations.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in (
        "outbox_event",
        "outbox_dead_letter",
        "integration_connection",
        "webhook_endpoint",
        "webhook_delivery",
        "integration_log",
        "background_job",
    ):
        op.execute(f"ALTER TABLE integrations.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE integrations.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON integrations.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )

    # Resolve the deferred SaaS usage-record reference to the outbox.
    op.execute("ALTER TABLE billing.usage_record NO FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE integrations.outbox_event NO FORCE ROW LEVEL SECURITY")
    op.execute(
        "ALTER TABLE billing.usage_record ADD CONSTRAINT fk_usage_record_event "
        "FOREIGN KEY (tenant_id, event_id) REFERENCES integrations.outbox_event (tenant_id, event_id)"
    )
    op.execute("ALTER TABLE billing.usage_record FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE integrations.outbox_event FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.execute("ALTER TABLE billing.usage_record DROP CONSTRAINT IF EXISTS fk_usage_record_event")
    for table in (
        "background_job",
        "integration_log",
        "webhook_delivery",
        "webhook_endpoint",
        "integration_connection",
        "outbox_dead_letter",
        "outbox_event",
    ):
        op.execute(f"DROP TABLE IF EXISTS integrations.{table}")
    op.execute("DROP SCHEMA IF EXISTS integrations")
