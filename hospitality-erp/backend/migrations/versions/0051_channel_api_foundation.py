"""Generic channel/API foundation (mappings, external links, sync inbox/jobs).

Revision ID: 0051_channel_api_foundation
Revises: 0050_website_booking_engine
Create Date: 2026-12-26
"""
from alembic import op

revision = "0051_channel_api_foundation"
down_revision = "0050_website_booking_engine"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE integrations.channel_mapping (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            connection_id uuid REFERENCES integrations.integration_connection (id),
            provider varchar(60) NOT NULL,
            direction varchar(20) NOT NULL DEFAULT 'both',
            local_entity_type varchar(60) NOT NULL,
            local_entity_id uuid NOT NULL,
            external_entity_type varchar(60) NOT NULL,
            external_entity_id varchar(160) NOT NULL,
            external_entity_name varchar(255),
            is_active boolean NOT NULL DEFAULT true,
            metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
            created_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_channel_mapping_property FOREIGN KEY (tenant_id, property_id)
                REFERENCES property.property (tenant_id, id),
            CONSTRAINT uq_channel_mapping_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_channel_mapping_external UNIQUE (tenant_id, provider, external_entity_type, external_entity_id, local_entity_type, local_entity_id),
            CONSTRAINT ck_channel_mapping_direction CHECK (direction IN ('inbound','outbound','both'))
        )
        """
    )
    op.execute("CREATE INDEX ix_channel_mapping_local ON integrations.channel_mapping (tenant_id, provider, local_entity_type, local_entity_id)")
    op.execute("CREATE INDEX ix_channel_mapping_external ON integrations.channel_mapping (tenant_id, provider, external_entity_type, external_entity_id)")

    op.execute(
        """
        CREATE TABLE integrations.external_reservation_link (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            reservation_id uuid,
            booking_request_id uuid,
            provider varchar(60) NOT NULL,
            connection_id uuid REFERENCES integrations.integration_connection (id),
            external_reservation_id varchar(160) NOT NULL,
            external_status varchar(80),
            payload_hash varchar(128),
            last_payload jsonb NOT NULL DEFAULT '{}'::jsonb,
            last_synced_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_external_reservation_property FOREIGN KEY (tenant_id, property_id)
                REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_external_reservation_reservation FOREIGN KEY (tenant_id, property_id, reservation_id)
                REFERENCES pms.reservation (tenant_id, property_id, id),
            CONSTRAINT fk_external_reservation_request FOREIGN KEY (tenant_id, booking_request_id)
                REFERENCES pms.booking_request (tenant_id, id),
            CONSTRAINT uq_external_reservation_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_external_reservation_provider_external UNIQUE (tenant_id, provider, external_reservation_id)
        )
        """
    )
    op.execute("CREATE INDEX ix_external_reservation_local ON integrations.external_reservation_link (tenant_id, reservation_id)")
    op.execute("CREATE INDEX ix_external_reservation_request ON integrations.external_reservation_link (tenant_id, booking_request_id)")

    op.execute(
        """
        CREATE TABLE integrations.channel_sync_job (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid,
            connection_id uuid REFERENCES integrations.integration_connection (id),
            provider varchar(60) NOT NULL,
            direction varchar(20) NOT NULL,
            resource_type varchar(60) NOT NULL,
            resource_id varchar(160),
            dedupe_key varchar(200),
            status varchar(20) NOT NULL DEFAULT 'pending',
            attempts integer NOT NULL DEFAULT 0,
            next_attempt_at timestamptz,
            payload jsonb NOT NULL DEFAULT '{}'::jsonb,
            last_error text,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_channel_sync_job_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_channel_sync_job_dedupe UNIQUE (tenant_id, provider, dedupe_key),
            CONSTRAINT ck_channel_sync_job_direction CHECK (direction IN ('inbound','outbound')),
            CONSTRAINT ck_channel_sync_job_status CHECK (status IN ('pending','processing','succeeded','failed','dead_letter')),
            CONSTRAINT ck_channel_sync_job_attempts CHECK (attempts >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_channel_sync_job_status ON integrations.channel_sync_job (tenant_id, status, next_attempt_at)")

    op.execute(
        """
        CREATE TABLE integrations.channel_inbox_event (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            connection_id uuid REFERENCES integrations.integration_connection (id),
            provider varchar(60) NOT NULL,
            external_event_id varchar(160),
            event_type varchar(120) NOT NULL,
            signature_valid boolean,
            payload_hash varchar(128) NOT NULL,
            payload jsonb NOT NULL DEFAULT '{}'::jsonb,
            status varchar(20) NOT NULL DEFAULT 'pending',
            error_message text,
            received_at timestamptz NOT NULL DEFAULT now(),
            processed_at timestamptz,
            CONSTRAINT uq_channel_inbox_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_channel_inbox_dedupe UNIQUE (tenant_id, provider, payload_hash),
            CONSTRAINT ck_channel_inbox_status CHECK (status IN ('pending','processed','failed','ignored'))
        )
        """
    )
    op.execute("CREATE INDEX ix_channel_inbox_status ON integrations.channel_inbox_event (tenant_id, status, received_at)")

    for table in ["channel_mapping", "external_reservation_link", "channel_sync_job", "channel_inbox_event"]:
        op.execute(f"ALTER TABLE integrations.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE integrations.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON integrations.{table} "
            f"USING (tenant_id = current_setting('app.tenant_id', true)::uuid) "
            f"WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid)"
        )

    op.execute(
        """
        INSERT INTO identity.permission (code, module_code)
        VALUES
            ('integrations.channel_mapping.read', 'N'),
            ('integrations.channel_mapping.manage', 'N')
        ON CONFLICT (code) DO NOTHING
        """
    )
    op.execute(
        """
        INSERT INTO identity.role_permission (tenant_id, role_id, permission_id, created_by)
        SELECT r.tenant_id, r.id, p.id, r.created_by
        FROM identity.role r
        JOIN identity.permission p ON p.code IN ('integrations.channel_mapping.read','integrations.channel_mapping.manage')
        WHERE r.code IN ('owner', 'administrator')
        ON CONFLICT DO NOTHING
        """
    )


def downgrade() -> None:
    op.execute("DELETE FROM identity.role_permission WHERE permission_id IN (SELECT id FROM identity.permission WHERE code IN ('integrations.channel_mapping.read','integrations.channel_mapping.manage'))")
    op.execute("DELETE FROM identity.permission WHERE code IN ('integrations.channel_mapping.read','integrations.channel_mapping.manage')")
    op.execute("DROP TABLE IF EXISTS integrations.channel_inbox_event")
    op.execute("DROP TABLE IF EXISTS integrations.channel_sync_job")
    op.execute("DROP TABLE IF EXISTS integrations.external_reservation_link")
    op.execute("DROP TABLE IF EXISTS integrations.channel_mapping")
