"""PMS reservation lifecycle with the R-13 overlap exclusion.

Revision ID: 0011_pms_reservations
Revises: 0010_pms_inventory_rates
Create Date: 2026-12-17
"""
from alembic import op

revision = "0011_pms_reservations"
down_revision = "0010_pms_inventory_rates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")

    op.execute(
        """
        CREATE TABLE pms.reservation_status (
            code varchar(30) PRIMARY KEY,
            name varchar(80) NOT NULL,
            blocks_availability boolean NOT NULL,
            is_terminal boolean NOT NULL,
            sort_order integer NOT NULL,
            CONSTRAINT ck_reservation_status_flags CHECK ((code IN ('confirmed', 'checked_in')) = blocks_availability)
        )
        """
    )
    op.execute(
        """
        INSERT INTO pms.reservation_status (code, name, blocks_availability, is_terminal, sort_order) VALUES
          ('tentative', 'Tentative', false, false, 1),
          ('confirmed', 'Confirmed', true, false, 2),
          ('checked_in', 'Checked in', true, false, 3),
          ('checked_out', 'Checked out', false, true, 4),
          ('cancelled', 'Cancelled', false, true, 5),
          ('no_show', 'No show', false, true, 6)
        """
    )

    op.execute(
        """
        CREATE TABLE pms.reservation_status_transition (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            from_code varchar(30) NOT NULL REFERENCES pms.reservation_status (code),
            to_code varchar(30) NOT NULL REFERENCES pms.reservation_status (code),
            is_allowed boolean NOT NULL DEFAULT true,
            description text,
            CONSTRAINT uq_status_transition UNIQUE (from_code, to_code),
            CONSTRAINT ck_status_transition_not_self CHECK (from_code <> to_code)
        )
        """
    )
    op.execute("CREATE INDEX ix_status_transition_from ON pms.reservation_status_transition (from_code, to_code)")
    op.execute(
        """
        INSERT INTO pms.reservation_status_transition (from_code, to_code, is_allowed) VALUES
          ('tentative', 'confirmed', true),
          ('tentative', 'cancelled', true),
          ('tentative', 'no_show', true),
          ('confirmed', 'checked_in', true),
          ('confirmed', 'cancelled', true),
          ('confirmed', 'no_show', true),
          ('checked_in', 'checked_out', true)
        """
    )

    op.execute(
        """
        CREATE TABLE pms.availability_block (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            accommodation_unit_id uuid NOT NULL,
            start_date date NOT NULL,
            end_date date NOT NULL,
            reason varchar(40) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            notes text,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_availability_block_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id)
                REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT uq_availability_block UNIQUE (tenant_id, accommodation_unit_id, start_date, end_date, reason),
            CONSTRAINT ck_availability_block_dates CHECK (end_date > start_date),
            CONSTRAINT ck_availability_block_status CHECK (status IN ('active', 'released'))
        )
        """
    )
    op.execute("CREATE INDEX ix_availability_block_unit_dates ON pms.availability_block (tenant_id, accommodation_unit_id, start_date, end_date)")
    op.execute("CREATE INDEX ix_availability_block_property_dates ON pms.availability_block (tenant_id, property_id, start_date, end_date)")

    op.execute(
        """
        CREATE TABLE pms.reservation (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            guest_profile_id uuid NOT NULL,
            accommodation_category_id uuid NOT NULL,
            accommodation_unit_id uuid,
            rate_plan_version_id uuid,
            status_code varchar(30) NOT NULL REFERENCES pms.reservation_status (code),
            check_in_date date NOT NULL,
            check_out_date date NOT NULL,
            adults integer NOT NULL DEFAULT 1,
            children integer NOT NULL DEFAULT 0,
            source varchar(30) NOT NULL DEFAULT 'direct',
            tentative_expires_at timestamptz,
            checked_in_at timestamptz,
            checked_out_at timestamptz,
            cancelled_at timestamptz,
            cancel_reason varchar(120),
            base_amount numeric(18,4) NOT NULL,
            discount_amount numeric(18,4) NOT NULL DEFAULT 0,
            tax_rate numeric(12,6) NOT NULL DEFAULT 0,
            tax_amount numeric(18,4) NOT NULL DEFAULT 0,
            total_amount numeric(18,4) NOT NULL,
            tax_code_id uuid,
            correlation_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_reservation_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_reservation_category FOREIGN KEY (tenant_id, accommodation_category_id)
                REFERENCES pms.accommodation_category (tenant_id, id),
            CONSTRAINT fk_reservation_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id)
                REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT fk_reservation_rate_version FOREIGN KEY (tenant_id, property_id, rate_plan_version_id)
                REFERENCES pms.rate_plan_version (tenant_id, property_id, id),
            -- guest_profile_id -> guests.guest_profile and tax_code_id -> finance.tax_code are added with their schemas.
            CONSTRAINT uq_reservation_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_reservation_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_reservation_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_reservation_dates CHECK (check_out_date > check_in_date),
            CONSTRAINT ck_reservation_guests CHECK (adults >= 1 AND children >= 0),
            CONSTRAINT ck_reservation_amounts CHECK (base_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0),
            CONSTRAINT ck_reservation_tentative_expiry CHECK (status_code <> 'tentative' OR tentative_expires_at IS NOT NULL),
            CONSTRAINT ck_reservation_assignment CHECK (
                status_code NOT IN ('confirmed', 'checked_in', 'checked_out') OR accommodation_unit_id IS NOT NULL
            )
        )
        """
    )
    op.execute("CREATE INDEX ix_reservation_property ON pms.reservation (tenant_id, property_id, check_in_date)")
    op.execute("CREATE INDEX ix_reservation_guest ON pms.reservation (tenant_id, guest_profile_id)")
    op.execute("CREATE INDEX ix_reservation_status ON pms.reservation (tenant_id, status_code, check_in_date)")
    op.execute("CREATE INDEX ix_reservation_tenant_unit_start ON pms.reservation (tenant_id, accommodation_unit_id, check_in_date, check_out_date)")
    op.execute(
        """
        ALTER TABLE pms.reservation
        ADD CONSTRAINT ex_reservation_no_overlap
        EXCLUDE USING gist (
            tenant_id WITH =,
            accommodation_unit_id WITH =,
            daterange(check_in_date, check_out_date, '[)') WITH &&
        )
        WHERE (status_code IN ('confirmed', 'checked_in') AND accommodation_unit_id IS NOT NULL)
        """
    )

    op.execute(
        """
        CREATE TABLE pms.reservation_nightly_rate (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            reservation_id uuid NOT NULL,
            stay_date date NOT NULL,
            base_amount numeric(18,4) NOT NULL,
            discount_amount numeric(18,4) NOT NULL DEFAULT 0,
            tax_rate numeric(12,6) NOT NULL DEFAULT 0,
            tax_amount numeric(18,4) NOT NULL DEFAULT 0,
            total_amount numeric(18,4) NOT NULL,
            tax_code_id uuid,
            CONSTRAINT fk_nightly_rate_reservation FOREIGN KEY (tenant_id, property_id, reservation_id)
                REFERENCES pms.reservation (tenant_id, property_id, id),
            CONSTRAINT uq_reservation_nightly_rate UNIQUE (tenant_id, reservation_id, stay_date),
            CONSTRAINT ck_nightly_rate_amounts CHECK (base_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_nightly_rate_reservation ON pms.reservation_nightly_rate (tenant_id, reservation_id, stay_date)")
    op.execute("CREATE INDEX ix_nightly_rate_date ON pms.reservation_nightly_rate (tenant_id, property_id, stay_date)")

    op.execute(
        """
        CREATE TABLE pms.reservation_change (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            reservation_id uuid NOT NULL,
            change_type varchar(40) NOT NULL,
            from_values jsonb,
            to_values jsonb NOT NULL,
            old_status_code varchar(30) REFERENCES pms.reservation_status (code),
            new_status_code varchar(30) REFERENCES pms.reservation_status (code),
            reason varchar(160),
            correlation_id uuid,
            changed_by uuid NOT NULL REFERENCES identity."user" (id),
            changed_at timestamptz NOT NULL,
            CONSTRAINT fk_reservation_change_reservation FOREIGN KEY (tenant_id, property_id, reservation_id)
                REFERENCES pms.reservation (tenant_id, property_id, id),
            CONSTRAINT ck_reservation_change_type CHECK (
                change_type IN ('created', 'status_changed', 'dates_changed', 'unit_changed', 'rate_changed', 'cancelled', 'guest_changed')
            )
        )
        """
    )
    op.execute("CREATE INDEX ix_reservation_change_reservation ON pms.reservation_change (tenant_id, reservation_id, changed_at)")
    op.execute("CREATE INDEX ix_reservation_change_property ON pms.reservation_change (tenant_id, property_id, change_type, changed_at)")

    for table in ("availability_block", "reservation"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON pms.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in ("availability_block", "reservation", "reservation_nightly_rate", "reservation_change"):
        op.execute(f"ALTER TABLE pms.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE pms.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON pms.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in ("reservation_change", "reservation_nightly_rate", "reservation", "availability_block", "reservation_status_transition", "reservation_status"):
        op.execute(f"DROP TABLE IF EXISTS pms.{table}")
