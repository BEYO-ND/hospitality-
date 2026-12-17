"""Guests, folios and payments.

Revision ID: 0012_guests_folios
Revises: 0011_pms_reservations
Create Date: 2026-12-17
"""
from alembic import op

revision = "0012_guests_folios"
down_revision = "0011_pms_reservations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS guests")

    op.execute(
        """
        CREATE TABLE guests.guest_profile (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            user_id uuid REFERENCES identity."user" (id),
            guest_type varchar(20) NOT NULL,
            first_name varchar(120),
            last_name varchar(120),
            company_name varchar(200),
            email varchar(255),
            phone varchar(40),
            id_type varchar(40),
            id_number varchar(80),
            date_of_birth date,
            address jsonb,
            preferences jsonb,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_guest_profile_user UNIQUE (tenant_id, user_id),
            CONSTRAINT uq_guest_profile_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_guest_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_guest_id_document ON guests.guest_profile (tenant_id, id_type, id_number) WHERE id_number IS NOT NULL"
    )
    op.execute("CREATE INDEX ix_guest_profile_tenant ON guests.guest_profile (tenant_id, status)")
    op.execute("CREATE INDEX ix_guest_profile_email ON guests.guest_profile (tenant_id, email)")
    op.execute("CREATE INDEX ix_guest_profile_phone ON guests.guest_profile (tenant_id, phone)")
    op.execute("CREATE INDEX ix_guest_profile_user ON guests.guest_profile (tenant_id, user_id)")

    # Resolves the deferred pms.reservation.guest_profile_id reference.
    # pms.reservation has FORCE RLS, and FK validation scans run as the owner; the
    # force flag is lifted only for the duration of this DDL statement, then restored.
    op.execute("ALTER TABLE pms.reservation NO FORCE ROW LEVEL SECURITY")
    op.execute(
        "ALTER TABLE pms.reservation ADD CONSTRAINT fk_reservation_guest "
        "FOREIGN KEY (tenant_id, guest_profile_id) REFERENCES guests.guest_profile (tenant_id, id)"
    )
    op.execute("ALTER TABLE pms.reservation FORCE ROW LEVEL SECURITY")

    op.execute(
        """
        CREATE TABLE guests.reservation_guest (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            reservation_id uuid NOT NULL,
            guest_profile_id uuid NOT NULL,
            guest_role varchar(20) NOT NULL,
            is_folio_authorized boolean NOT NULL DEFAULT false,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_reservation_guest_reservation FOREIGN KEY (tenant_id, reservation_id) REFERENCES pms.reservation (tenant_id, id),
            CONSTRAINT fk_reservation_guest_profile FOREIGN KEY (tenant_id, guest_profile_id) REFERENCES guests.guest_profile (tenant_id, id),
            CONSTRAINT uq_reservation_guest UNIQUE (tenant_id, reservation_id, guest_profile_id)
        )
        """
    )
    op.execute("CREATE INDEX ix_reservation_guest_reservation ON guests.reservation_guest (tenant_id, reservation_id)")
    op.execute("CREATE INDEX ix_reservation_guest_profile ON guests.reservation_guest (tenant_id, guest_profile_id)")

    op.execute(
        """
        CREATE TABLE guests.folio (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            guest_profile_id uuid NOT NULL,
            reservation_id uuid,
            legal_entity_id uuid NOT NULL,
            accounting_book_id uuid NOT NULL,
            source_type varchar(30) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'open',
            opened_at timestamptz NOT NULL,
            closed_at timestamptz,
            finance_reference varchar(120),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_folio_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_folio_guest FOREIGN KEY (tenant_id, guest_profile_id) REFERENCES guests.guest_profile (tenant_id, id),
            CONSTRAINT fk_folio_reservation FOREIGN KEY (tenant_id, reservation_id) REFERENCES pms.reservation (tenant_id, id),
            CONSTRAINT fk_folio_legal_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            -- accounting_book_id -> finance.accounting_book is added with the finance schema.
            CONSTRAINT uq_folio_code UNIQUE (tenant_id, property_id, code),
            CONSTRAINT uq_folio_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_folio_scope_id UNIQUE (tenant_id, property_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_folio_property ON guests.folio (tenant_id, property_id, opened_at)")
    op.execute("CREATE INDEX ix_folio_guest ON guests.folio (tenant_id, guest_profile_id)")
    op.execute("CREATE INDEX ix_folio_reservation ON guests.folio (tenant_id, reservation_id)")
    op.execute("CREATE INDEX ix_folio_status ON guests.folio (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE guests.folio_authorization (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            folio_id uuid NOT NULL,
            guest_profile_id uuid NOT NULL,
            module_code varchar(40) NOT NULL,
            max_amount numeric(18,4),
            valid_from timestamptz NOT NULL,
            valid_to timestamptz,
            status varchar(20) NOT NULL DEFAULT 'active',
            granted_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_authorization_folio FOREIGN KEY (tenant_id, property_id, folio_id) REFERENCES guests.folio (tenant_id, property_id, id),
            CONSTRAINT fk_authorization_guest FOREIGN KEY (tenant_id, guest_profile_id) REFERENCES guests.guest_profile (tenant_id, id),
            -- module_code -> platform.module(code) is added after R-23 (module-code taxonomy) is decided.
            CONSTRAINT uq_folio_authorization UNIQUE (tenant_id, folio_id, guest_profile_id, module_code),
            CONSTRAINT ck_authorization_dates CHECK (valid_to IS NULL OR valid_to >= valid_from),
            CONSTRAINT ck_authorization_amount CHECK (max_amount IS NULL OR max_amount >= 0),
            CONSTRAINT ck_authorization_status CHECK (status IN ('active', 'revoked', 'expired'))
        )
        """
    )
    op.execute("CREATE INDEX ix_authorization_folio ON guests.folio_authorization (tenant_id, folio_id)")
    op.execute("CREATE INDEX ix_authorization_guest ON guests.folio_authorization (tenant_id, guest_profile_id, status)")
    op.execute("CREATE INDEX ix_authorization_module ON guests.folio_authorization (tenant_id, module_code, status)")

    op.execute(
        """
        CREATE TABLE guests.folio_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            folio_id uuid NOT NULL,
            idempotency_key varchar(120) NOT NULL,
            line_type varchar(30) NOT NULL,
            source_module varchar(40) NOT NULL,
            source_id uuid,
            source_event_id uuid,
            description varchar(255) NOT NULL,
            quantity numeric(18,4) NOT NULL DEFAULT 1,
            unit_amount numeric(18,4) NOT NULL,
            discount_amount numeric(18,4) NOT NULL DEFAULT 0,
            tax_rate numeric(12,6) NOT NULL DEFAULT 0,
            tax_amount numeric(18,4) NOT NULL DEFAULT 0,
            amount numeric(18,4) NOT NULL,
            tax_code_id uuid,
            status varchar(20) NOT NULL DEFAULT 'active',
            reversal_of_line_id uuid,
            finance_reference varchar(120),
            correlation_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_folio_line_folio FOREIGN KEY (tenant_id, property_id, folio_id) REFERENCES guests.folio (tenant_id, property_id, id),
            -- tax_code_id -> finance.tax_code is added with the finance schema.
            CONSTRAINT uq_folio_line_idempotency UNIQUE (tenant_id, folio_id, idempotency_key),
            CONSTRAINT uq_folio_line_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_folio_line_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_folio_line_amounts CHECK (quantity > 0 AND unit_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0),
            CONSTRAINT ck_folio_line_no_self_reversal CHECK (reversal_of_line_id <> id),
            CONSTRAINT ck_folio_line_status CHECK (status IN ('active', 'voided')),
            CONSTRAINT fk_folio_line_reversal FOREIGN KEY (tenant_id, property_id, reversal_of_line_id)
                REFERENCES guests.folio_line (tenant_id, property_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_folio_line_folio ON guests.folio_line (tenant_id, folio_id, created_at)")
    op.execute("CREATE INDEX ix_folio_line_source ON guests.folio_line (tenant_id, source_module, source_id)")
    op.execute("CREATE INDEX ix_folio_line_tax_code ON guests.folio_line (tenant_id, tax_code_id)")

    op.execute(
        """
        CREATE TABLE guests.folio_line_tax (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            folio_id uuid NOT NULL,
            folio_line_id uuid NOT NULL,
            tax_code_id uuid NOT NULL,
            calculation_order integer NOT NULL,
            tax_rate numeric(12,6) NOT NULL,
            tax_amount numeric(18,4) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_line_tax_line FOREIGN KEY (tenant_id, property_id, folio_line_id) REFERENCES guests.folio_line (tenant_id, property_id, id),
            -- tax_code_id -> finance.tax_code is added with the finance schema.
            CONSTRAINT uq_folio_line_tax UNIQUE (tenant_id, folio_line_id, tax_code_id, calculation_order),
            CONSTRAINT ck_folio_line_tax_amount CHECK (tax_amount >= 0 AND tax_rate >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_folio_line_tax_line ON guests.folio_line_tax (tenant_id, folio_line_id, calculation_order)")
    op.execute("CREATE INDEX ix_folio_line_tax_tax_code ON guests.folio_line_tax (tenant_id, tax_code_id)")

    op.execute(
        """
        CREATE TABLE guests.deposit (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            guest_profile_id uuid NOT NULL,
            reservation_id uuid,
            folio_id uuid,
            amount numeric(18,4) NOT NULL,
            deposit_policy_code varchar(40) NOT NULL,
            received_at timestamptz NOT NULL,
            method varchar(30) NOT NULL,
            reference varchar(120),
            status varchar(20) NOT NULL DEFAULT 'held',
            applied_at timestamptz,
            refunded_at timestamptz,
            finance_reference varchar(120),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_deposit_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_deposit_guest FOREIGN KEY (tenant_id, guest_profile_id) REFERENCES guests.guest_profile (tenant_id, id),
            CONSTRAINT fk_deposit_reservation FOREIGN KEY (tenant_id, reservation_id) REFERENCES pms.reservation (tenant_id, id),
            CONSTRAINT fk_deposit_folio FOREIGN KEY (tenant_id, property_id, folio_id) REFERENCES guests.folio (tenant_id, property_id, id),
            CONSTRAINT uq_deposit_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_deposit_amount CHECK (amount > 0),
            CONSTRAINT ck_deposit_dates CHECK (applied_at IS NULL OR applied_at >= received_at),
            CONSTRAINT ck_deposit_refund CHECK (status <> 'refunded' OR refunded_at IS NOT NULL),
            CONSTRAINT ck_deposit_status CHECK (status IN ('held', 'applied', 'refunded', 'cancelled'))
        )
        """
    )
    op.execute("CREATE INDEX ix_deposit_property ON guests.deposit (tenant_id, property_id, received_at)")
    op.execute("CREATE INDEX ix_deposit_reservation ON guests.deposit (tenant_id, reservation_id)")
    op.execute("CREATE INDEX ix_deposit_folio ON guests.deposit (tenant_id, folio_id)")
    op.execute("CREATE INDEX ix_deposit_guest ON guests.deposit (tenant_id, guest_profile_id)")

    op.execute(
        """
        CREATE TABLE guests.folio_payment (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            folio_id uuid NOT NULL,
            deposit_id uuid,
            idempotency_key varchar(120) NOT NULL,
            method varchar(30) NOT NULL,
            amount numeric(18,4) NOT NULL,
            paid_at timestamptz NOT NULL,
            reference varchar(120),
            status varchar(20) NOT NULL DEFAULT 'captured',
            finance_reference varchar(120),
            correlation_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_folio_payment_folio FOREIGN KEY (tenant_id, property_id, folio_id) REFERENCES guests.folio (tenant_id, property_id, id),
            CONSTRAINT fk_folio_payment_deposit FOREIGN KEY (tenant_id, deposit_id) REFERENCES guests.deposit (tenant_id, id),
            CONSTRAINT uq_folio_payment_idempotency UNIQUE (tenant_id, folio_id, idempotency_key),
            CONSTRAINT uq_folio_payment_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_folio_payment_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_folio_payment_amount CHECK (amount > 0),
            CONSTRAINT ck_folio_payment_status CHECK (status IN ('captured', 'voided', 'refunded'))
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_payment_per_deposit ON guests.folio_payment (tenant_id, deposit_id) WHERE status = 'captured' AND deposit_id IS NOT NULL"
    )
    op.execute("CREATE INDEX ix_folio_payment_folio ON guests.folio_payment (tenant_id, folio_id, paid_at)")
    op.execute("CREATE INDEX ix_folio_payment_deposit ON guests.folio_payment (tenant_id, deposit_id)")
    op.execute("CREATE INDEX ix_folio_payment_status ON guests.folio_payment (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE guests.payment_allocation (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            payment_id uuid NOT NULL,
            folio_line_id uuid NOT NULL,
            amount numeric(18,4) NOT NULL,
            allocated_at timestamptz NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_allocation_payment FOREIGN KEY (tenant_id, property_id, payment_id) REFERENCES guests.folio_payment (tenant_id, property_id, id),
            CONSTRAINT fk_allocation_line FOREIGN KEY (tenant_id, property_id, folio_line_id) REFERENCES guests.folio_line (tenant_id, property_id, id),
            CONSTRAINT ck_payment_allocation_amount CHECK (amount > 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_allocation_payment ON guests.payment_allocation (tenant_id, payment_id)")
    op.execute("CREATE INDEX ix_allocation_line ON guests.payment_allocation (tenant_id, folio_line_id)")
    op.execute("CREATE INDEX ix_allocation_property ON guests.payment_allocation (tenant_id, property_id, allocated_at)")

    op.execute(
        """
        CREATE TABLE guests.refund (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            folio_id uuid NOT NULL,
            payment_id uuid,
            deposit_id uuid,
            approval_id uuid,
            amount numeric(18,4) NOT NULL,
            reason varchar(160) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'pending',
            requested_by uuid NOT NULL REFERENCES identity."user" (id),
            approved_by uuid REFERENCES identity."user" (id),
            processed_at timestamptz,
            finance_reference varchar(120),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_refund_folio FOREIGN KEY (tenant_id, property_id, folio_id) REFERENCES guests.folio (tenant_id, property_id, id),
            CONSTRAINT fk_refund_payment FOREIGN KEY (tenant_id, payment_id) REFERENCES guests.folio_payment (tenant_id, id),
            CONSTRAINT fk_refund_deposit FOREIGN KEY (tenant_id, deposit_id) REFERENCES guests.deposit (tenant_id, id),
            -- approval_id -> identity.sensitive_action_approval is added with that table.
            CONSTRAINT ck_refund_amount CHECK (amount > 0),
            CONSTRAINT ck_refund_target CHECK (payment_id IS NOT NULL OR deposit_id IS NOT NULL),
            CONSTRAINT ck_refund_status CHECK (status IN ('pending', 'approved', 'processed', 'rejected', 'cancelled'))
        )
        """
    )
    op.execute("CREATE INDEX ix_refund_folio ON guests.refund (tenant_id, folio_id, created_at)")
    op.execute("CREATE INDEX ix_refund_status ON guests.refund (tenant_id, status)")
    op.execute("CREATE INDEX ix_refund_deposit ON guests.refund (tenant_id, deposit_id)")
    op.execute("CREATE INDEX ix_refund_payment ON guests.refund (tenant_id, payment_id)")

    tables = [
        "guest_profile",
        "reservation_guest",
        "folio",
        "folio_authorization",
        "folio_line",
        "deposit",
        "folio_payment",
        "refund",
    ]
    for table in tables:
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON guests.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in [
        "guest_profile",
        "reservation_guest",
        "folio",
        "folio_authorization",
        "folio_line",
        "folio_line_tax",
        "deposit",
        "folio_payment",
        "payment_allocation",
        "refund",
    ]:
        op.execute(f"ALTER TABLE guests.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE guests.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON guests.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    op.execute("ALTER TABLE pms.reservation DROP CONSTRAINT IF EXISTS fk_reservation_guest")
    for table in (
        "refund",
        "payment_allocation",
        "folio_payment",
        "deposit",
        "folio_line_tax",
        "folio_line",
        "folio_authorization",
        "folio",
        "reservation_guest",
        "guest_profile",
    ):
        op.execute(f"DROP TABLE IF EXISTS guests.{table}")
    op.execute("DROP SCHEMA IF EXISTS guests")
