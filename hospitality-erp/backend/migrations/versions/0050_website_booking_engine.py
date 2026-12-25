"""External website booking engine: connections and booking requests.

Revision ID: 0050_website_booking_engine
Revises: 0049_membership_department
Create Date: 2026-12-25
"""
from alembic import op

revision = "0050_website_booking_engine"
down_revision = "0049_membership_department"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE integrations.website_connection (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            name varchar(160) NOT NULL,
            website_domain varchar(255),
            allowed_origins jsonb NOT NULL DEFAULT '[]'::jsonb,
            booking_mode varchar(30) NOT NULL DEFAULT 'request_to_book',
            status varchar(20) NOT NULL DEFAULT 'active',
            api_key_hash varchar(128) NOT NULL,
            api_key_prefix varchar(16) NOT NULL,
            config jsonb NOT NULL DEFAULT '{}'::jsonb,
            last_used_at timestamptz,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_website_connection_property FOREIGN KEY (tenant_id, property_id)
                REFERENCES property.property (tenant_id, id),
            CONSTRAINT uq_website_connection_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_website_connection_name UNIQUE (tenant_id, property_id, name),
            CONSTRAINT uq_website_connection_key_hash UNIQUE (api_key_hash),
            CONSTRAINT ck_website_connection_mode CHECK (booking_mode IN ('request_to_book','instant_confirmation','deposit_confirmation')),
            CONSTRAINT ck_website_connection_status CHECK (status IN ('active','disabled'))
        )
        """
    )
    op.execute("CREATE INDEX ix_website_connection_property ON integrations.website_connection (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_website_connection_active ON integrations.website_connection (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE integrations.website_connection_key (
            api_key_hash varchar(128) PRIMARY KEY,
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            website_connection_id uuid NOT NULL,
            is_active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_website_connection_key_connection FOREIGN KEY (tenant_id, website_connection_id)
                REFERENCES integrations.website_connection (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    op.execute("CREATE INDEX ix_website_connection_key_connection ON integrations.website_connection_key (tenant_id, website_connection_id)")


    op.execute(
        """
        CREATE TABLE pms.booking_request (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            website_connection_id uuid NOT NULL,
            reservation_id uuid,
            guest_profile_id uuid,
            accommodation_category_id uuid,
            accommodation_unit_id uuid,
            request_status varchar(40) NOT NULL DEFAULT 'received',
            payment_status varchar(30) NOT NULL DEFAULT 'not_required',
            source varchar(40) NOT NULL DEFAULT 'website',
            booking_mode varchar(30) NOT NULL,
            guest_first_name varchar(120) NOT NULL,
            guest_last_name varchar(120) NOT NULL,
            guest_email varchar(255),
            guest_phone varchar(60),
            guest_country varchar(80),
            check_in_date date NOT NULL,
            check_out_date date NOT NULL,
            adults integer NOT NULL DEFAULT 1,
            children integer NOT NULL DEFAULT 0,
            currency_code varchar(3) NOT NULL DEFAULT 'LKR',
            nightly_rates jsonb NOT NULL DEFAULT '[]'::jsonb,
            subtotal_amount numeric(18,4) NOT NULL DEFAULT 0,
            discount_amount numeric(18,4) NOT NULL DEFAULT 0,
            tax_amount numeric(18,4) NOT NULL DEFAULT 0,
            total_amount numeric(18,4) NOT NULL DEFAULT 0,
            deposit_amount numeric(18,4) NOT NULL DEFAULT 0,
            pricing_snapshot jsonb NOT NULL DEFAULT '{}'::jsonb,
            special_requests text,
            management_notes text,
            decline_reason text,
            idempotency_key varchar(120),
            hold_expires_at timestamptz,
            guest_response_token_hash varchar(128),
            alternative_check_in_date date,
            alternative_check_out_date date,
            alternative_total_amount numeric(18,4),
            assigned_to_user_id uuid,
            reviewed_by uuid,
            reviewed_at timestamptz,
            confirmed_at timestamptz,
            cancelled_at timestamptz,
            correlation_id uuid,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_booking_request_property FOREIGN KEY (tenant_id, property_id)
                REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_booking_request_connection FOREIGN KEY (tenant_id, website_connection_id)
                REFERENCES integrations.website_connection (tenant_id, id),
            CONSTRAINT fk_booking_request_reservation FOREIGN KEY (tenant_id, property_id, reservation_id)
                REFERENCES pms.reservation (tenant_id, property_id, id),
            CONSTRAINT fk_booking_request_guest FOREIGN KEY (tenant_id, guest_profile_id)
                REFERENCES guests.guest_profile (tenant_id, id),
            CONSTRAINT fk_booking_request_category FOREIGN KEY (tenant_id, accommodation_category_id)
                REFERENCES pms.accommodation_category (tenant_id, id),
            CONSTRAINT fk_booking_request_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id)
                REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT uq_booking_request_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_booking_request_connection_idempotency UNIQUE (website_connection_id, idempotency_key),
            CONSTRAINT ck_booking_request_dates CHECK (check_out_date > check_in_date),
            CONSTRAINT ck_booking_request_guests CHECK (adults >= 1 AND children >= 0),
            CONSTRAINT ck_booking_request_amounts CHECK (
                subtotal_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0
                AND total_amount >= 0 AND deposit_amount >= 0
            ),
            CONSTRAINT ck_booking_request_status CHECK (request_status IN (
                'received','under_review','additional_information_required','alternative_proposed',
                'awaiting_guest_acceptance','awaiting_deposit','confirmed','declined','cancelled','expired'
            )),
            CONSTRAINT ck_booking_request_payment_status CHECK (payment_status IN (
                'not_required','deposit_requested','pending','paid','partially_paid','failed','refunded','reconciliation_required'
            )),
            CONSTRAINT ck_booking_request_mode CHECK (booking_mode IN ('request_to_book','instant_confirmation','deposit_confirmation'))
        )
        """
    )
    op.execute("CREATE INDEX ix_booking_request_property ON pms.booking_request (tenant_id, property_id, created_at DESC)")
    op.execute("CREATE INDEX ix_booking_request_status ON pms.booking_request (tenant_id, request_status, created_at DESC)")
    op.execute("CREATE INDEX ix_booking_request_connection ON pms.booking_request (tenant_id, website_connection_id, created_at DESC)")
    op.execute("CREATE INDEX ix_booking_request_reservation ON pms.booking_request (tenant_id, reservation_id)")
    op.execute("CREATE INDEX ix_booking_request_dates ON pms.booking_request (tenant_id, property_id, check_in_date, check_out_date)")
    op.execute("CREATE INDEX ix_booking_request_hold ON pms.booking_request (tenant_id, request_status, hold_expires_at)")

    op.execute(
        """
        CREATE TABLE pms.booking_request_event (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            booking_request_id uuid NOT NULL,
            event_type varchar(60) NOT NULL,
            from_status varchar(40),
            to_status varchar(40),
            actor_type varchar(20) NOT NULL,
            actor_user_id uuid REFERENCES identity."user" (id),
            message text,
            payload jsonb NOT NULL DEFAULT '{}'::jsonb,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_booking_request_event_request FOREIGN KEY (tenant_id, booking_request_id)
                REFERENCES pms.booking_request (tenant_id, id) ON DELETE CASCADE
        )
        """
    )
    op.execute("CREATE INDEX ix_booking_request_event_request ON pms.booking_request_event (tenant_id, booking_request_id, created_at)")

    # RLS
    for table, schema in [("website_connection", "integrations"), ("booking_request", "pms"), ("booking_request_event", "pms")]:
        op.execute(f"ALTER TABLE {schema}.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {schema}.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {schema}.{table} "
            f"USING (tenant_id = current_setting('app.tenant_id', true)::uuid) "
            f"WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid)"
        )


    # Permissions for the new capability (idempotent).
    op.execute(
        """
        INSERT INTO identity.permission (code, module_code)
        VALUES
            ('integrations.website_connection.read', 'N'),
            ('integrations.website_connection.manage', 'N'),
            ('pms.booking_request.read', 'D'),
            ('pms.booking_request.review', 'D')
        ON CONFLICT (code) DO NOTHING
        """
    )
    op.execute(
        """
        INSERT INTO identity.role_permission (tenant_id, role_id, permission_id, created_by)
        SELECT r.tenant_id, r.id, p.id, r.created_by
        FROM identity.role r
        JOIN identity.permission p ON p.code IN (
            'integrations.website_connection.read',
            'integrations.website_connection.manage',
            'pms.booking_request.read',
            'pms.booking_request.review'
        )
        WHERE r.code IN ('owner', 'administrator')
        ON CONFLICT DO NOTHING
        """
    )


def downgrade() -> None:
    op.execute("DELETE FROM identity.role_permission WHERE permission_id IN (SELECT id FROM identity.permission WHERE code IN ('integrations.website_connection.read','integrations.website_connection.manage','pms.booking_request.read','pms.booking_request.review'))")
    op.execute("DELETE FROM identity.permission WHERE code IN ('integrations.website_connection.read','integrations.website_connection.manage','pms.booking_request.read','pms.booking_request.review')")
    op.execute("DROP TABLE IF EXISTS pms.booking_request_event")
    op.execute("DROP TABLE IF EXISTS pms.booking_request")
    op.execute("DROP TABLE IF EXISTS integrations.website_connection")
