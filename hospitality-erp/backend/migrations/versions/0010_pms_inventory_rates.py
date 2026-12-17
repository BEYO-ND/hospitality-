"""PMS accommodation inventory and pricing.

Revision ID: 0010_pms_inventory_rates
Revises: 0009_billing
Create Date: 2026-12-17
"""
from alembic import op

revision = "0010_pms_inventory_rates"
down_revision = "0009_billing"
branch_labels = None
depends_on = None

ZERO = "'00000000-0000-0000-0000-000000000000'::uuid"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS pms")

    op.execute(
        """
        CREATE TABLE pms.accommodation_category (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            category_type varchar(30) NOT NULL,
            capacity_adults integer NOT NULL DEFAULT 1,
            capacity_children integer NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_category_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT uq_accommodation_category_code UNIQUE (tenant_id, property_id, code),
            CONSTRAINT uq_category_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_category_capacity CHECK (capacity_adults >= 1 AND capacity_children >= 0),
            CONSTRAINT ck_category_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_category_property ON pms.accommodation_category (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_category_code ON pms.accommodation_category (tenant_id, property_id, code)")

    op.execute(
        """
        CREATE TABLE pms.accommodation_unit (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            accommodation_category_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(120),
            status varchar(20) NOT NULL DEFAULT 'active',
            floor varchar(20),
            area_sqm numeric(12,2),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_unit_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_unit_category FOREIGN KEY (tenant_id, accommodation_category_id) REFERENCES pms.accommodation_category (tenant_id, id),
            CONSTRAINT uq_accommodation_unit_code UNIQUE (tenant_id, property_id, code),
            CONSTRAINT uq_unit_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_unit_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_unit_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_unit_property ON pms.accommodation_unit (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_unit_category ON pms.accommodation_unit (tenant_id, accommodation_category_id)")
    op.execute("CREATE INDEX ix_unit_code ON pms.accommodation_unit (tenant_id, property_id, code)")

    op.execute(
        """
        CREATE TABLE pms.accommodation_unit_attribute (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            accommodation_unit_id uuid NOT NULL,
            key varchar(80) NOT NULL,
            value jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_unit_attribute_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id)
                REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT uq_unit_attribute UNIQUE (tenant_id, accommodation_unit_id, key)
        )
        """
    )
    op.execute("CREATE INDEX ix_unit_attribute_unit ON pms.accommodation_unit_attribute (tenant_id, accommodation_unit_id)")
    op.execute("CREATE INDEX ix_unit_attribute_value ON pms.accommodation_unit_attribute USING gin (value)")

    op.execute(
        """
        CREATE TABLE pms.rate_plan (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL REFERENCES property.property (id),
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            description text,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_rate_plan_code UNIQUE (tenant_id, property_id, code),
            CONSTRAINT uq_rate_plan_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_rate_plan_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_rate_plan_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_rate_plan_property ON pms.rate_plan (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_rate_plan_code ON pms.rate_plan (tenant_id, property_id, code)")

    op.execute(
        """
        CREATE TABLE pms.rate_plan_version (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            rate_plan_id uuid NOT NULL,
            version_no integer NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'draft',
            cancellation_policy jsonb,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_rate_plan_version_plan FOREIGN KEY (tenant_id, property_id, rate_plan_id)
                REFERENCES pms.rate_plan (tenant_id, property_id, id),
            CONSTRAINT uq_rate_plan_version UNIQUE (tenant_id, rate_plan_id, version_no),
            CONSTRAINT uq_rate_plan_version_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_rate_plan_version_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_rate_plan_version_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_rate_plan_version_status CHECK (status IN ('draft', 'active', 'expired'))
        )
        """
    )
    op.execute("CREATE INDEX ix_rate_plan_version_plan ON pms.rate_plan_version (tenant_id, rate_plan_id)")
    op.execute("CREATE INDEX ix_rate_plan_version_effective ON pms.rate_plan_version (tenant_id, property_id, effective_from, effective_to)")

    op.execute(
        """
        CREATE TABLE pms.season (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL REFERENCES property.property (id),
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            start_date date NOT NULL,
            end_date date NOT NULL,
            priority integer NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_season_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_season_dates CHECK (end_date >= start_date),
            CONSTRAINT ck_season_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_season_code ON pms.season (tenant_id, property_id, code, EXTRACT(YEAR FROM start_date))"
    )
    op.execute("CREATE INDEX ix_season_property_dates ON pms.season (tenant_id, property_id, start_date, end_date)")
    op.execute("CREATE INDEX ix_season_code ON pms.season (tenant_id, property_id, code)")

    op.execute(
        """
        CREATE TABLE pms.rate (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            rate_plan_version_id uuid NOT NULL,
            accommodation_category_id uuid NOT NULL,
            season_id uuid,
            amount numeric(18,4) NOT NULL,
            min_stay_nights integer NOT NULL DEFAULT 1,
            max_stay_nights integer,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_rate_version FOREIGN KEY (tenant_id, property_id, rate_plan_version_id)
                REFERENCES pms.rate_plan_version (tenant_id, property_id, id),
            CONSTRAINT fk_rate_category FOREIGN KEY (tenant_id, accommodation_category_id)
                REFERENCES pms.accommodation_category (tenant_id, id),
            CONSTRAINT fk_rate_season FOREIGN KEY (tenant_id, season_id) REFERENCES pms.season (tenant_id, id),
            CONSTRAINT ck_rate_amount CHECK (amount >= 0),
            CONSTRAINT ck_rate_stay_nights CHECK (max_stay_nights IS NULL OR max_stay_nights >= min_stay_nights),
            CONSTRAINT ck_rate_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_rate_scope ON pms.rate (tenant_id, rate_plan_version_id, accommodation_category_id, COALESCE(season_id, {ZERO}), min_stay_nights, COALESCE(max_stay_nights, 0))"
    )
    op.execute("CREATE INDEX ix_rate_version ON pms.rate (tenant_id, rate_plan_version_id)")
    op.execute("CREATE INDEX ix_rate_category ON pms.rate (tenant_id, accommodation_category_id)")
    op.execute("CREATE INDEX ix_rate_season ON pms.rate (tenant_id, season_id)")

    tables = [
        "accommodation_category",
        "accommodation_unit",
        "accommodation_unit_attribute",
        "rate_plan",
        "rate_plan_version",
        "season",
        "rate",
    ]
    for table in tables:
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON pms.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )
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
    for table in (
        "rate",
        "season",
        "rate_plan_version",
        "rate_plan",
        "accommodation_unit_attribute",
        "accommodation_unit",
        "accommodation_category",
    ):
        op.execute(f"DROP TABLE IF EXISTS pms.{table}")
    op.execute("DROP SCHEMA IF EXISTS pms")
