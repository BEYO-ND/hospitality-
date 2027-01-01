"""Room planner buildings, floors, facilities and layouts.

Revision ID: 0052_room_planner_layouts
Revises: 0051_channel_api_foundation
Create Date: 2027-01-02
"""
from alembic import op

revision = "0052_room_planner_layouts"
down_revision = "0051_channel_api_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE pms.building (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            kind varchar(40) NOT NULL DEFAULT 'building',
            description text,
            sort_order integer NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'active',
            version integer NOT NULL DEFAULT 1,
            created_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_building_property FOREIGN KEY (tenant_id, property_id)
                REFERENCES property.property (tenant_id, id),
            CONSTRAINT uq_building_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_building_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT uq_building_code UNIQUE (tenant_id, property_id, code),
            CONSTRAINT ck_building_status CHECK (status IN ('active','inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_building_property ON pms.building (tenant_id, property_id)")

    op.execute(
        """
        CREATE TABLE pms.floor (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            building_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            level integer NOT NULL DEFAULT 0,
            sort_order integer NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'active',
            version integer NOT NULL DEFAULT 1,
            created_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_floor_building_scope FOREIGN KEY (tenant_id, property_id, building_id)
                REFERENCES pms.building (tenant_id, property_id, id),
            CONSTRAINT uq_floor_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_floor_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT uq_floor_code UNIQUE (tenant_id, property_id, building_id, code),
            CONSTRAINT ck_floor_status CHECK (status IN ('active','inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_floor_building ON pms.floor (tenant_id, building_id)")
    op.execute("CREATE INDEX ix_floor_property ON pms.floor (tenant_id, property_id)")

    op.execute(
        """
        CREATE TABLE pms.hotel_facility (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            building_id uuid,
            floor_id uuid,
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            kind varchar(40) NOT NULL DEFAULT 'facility',
            status varchar(20) NOT NULL DEFAULT 'active',
            description text,
            version integer NOT NULL DEFAULT 1,
            created_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_hotel_facility_property FOREIGN KEY (tenant_id, property_id)
                REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_hotel_facility_building FOREIGN KEY (tenant_id, property_id, building_id)
                REFERENCES pms.building (tenant_id, property_id, id),
            CONSTRAINT fk_hotel_facility_floor FOREIGN KEY (tenant_id, property_id, floor_id)
                REFERENCES pms.floor (tenant_id, property_id, id),
            CONSTRAINT uq_hotel_facility_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_hotel_facility_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT uq_hotel_facility_code UNIQUE (tenant_id, property_id, code),
            CONSTRAINT ck_hotel_facility_status CHECK (status IN ('active','inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_hotel_facility_property ON pms.hotel_facility (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_hotel_facility_floor ON pms.hotel_facility (tenant_id, floor_id)")

    op.execute(
        """
        CREATE TABLE pms.room_layout (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            building_id uuid,
            floor_id uuid,
            scope_type varchar(20) NOT NULL,
            name varchar(120) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            version_no integer NOT NULL DEFAULT 1,
            canvas_width integer NOT NULL DEFAULT 1600,
            canvas_height integer NOT NULL DEFAULT 900,
            grid_size integer NOT NULL DEFAULT 10,
            background jsonb,
            published_at timestamptz,
            version integer NOT NULL DEFAULT 1,
            created_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_room_layout_property FOREIGN KEY (tenant_id, property_id)
                REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_room_layout_building FOREIGN KEY (tenant_id, property_id, building_id)
                REFERENCES pms.building (tenant_id, property_id, id),
            CONSTRAINT fk_room_layout_floor FOREIGN KEY (tenant_id, property_id, floor_id)
                REFERENCES pms.floor (tenant_id, property_id, id),
            CONSTRAINT uq_room_layout_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_room_layout_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_room_layout_scope_type CHECK (scope_type IN ('property','building','floor')),
            CONSTRAINT ck_room_layout_status CHECK (status IN ('draft','published','archived'))
        )
        """
    )
    op.execute("CREATE INDEX ix_room_layout_scope ON pms.room_layout (tenant_id, property_id, scope_type, building_id, floor_id)")

    op.execute(
        """
        CREATE TABLE pms.room_layout_element (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            layout_id uuid NOT NULL,
            element_type varchar(30) NOT NULL,
            ref_type varchar(20) NOT NULL DEFAULT 'none',
            ref_id uuid,
            label varchar(120),
            x numeric(12,2) NOT NULL DEFAULT 0,
            y numeric(12,2) NOT NULL DEFAULT 0,
            width numeric(12,2) NOT NULL DEFAULT 120,
            height numeric(12,2) NOT NULL DEFAULT 80,
            rotation numeric(8,2) NOT NULL DEFAULT 0,
            z_index integer NOT NULL DEFAULT 0,
            shape varchar(30) NOT NULL DEFAULT 'rect',
            style jsonb,
            points jsonb,
            locked boolean NOT NULL DEFAULT false,
            visible boolean NOT NULL DEFAULT true,
            version integer NOT NULL DEFAULT 1,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_rle_layout FOREIGN KEY (tenant_id, layout_id)
                REFERENCES pms.room_layout (tenant_id, id) ON DELETE CASCADE,
            CONSTRAINT uq_room_layout_element_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_rle_type CHECK (element_type IN ('room','facility','shape','label','wall','door','window','corridor')),
            CONSTRAINT ck_rle_ref_type CHECK (ref_type IN ('room','facility','none'))
        )
        """
    )
    op.execute("CREATE INDEX ix_rle_layout ON pms.room_layout_element (tenant_id, layout_id)")
    op.execute("CREATE INDEX ix_rle_ref ON pms.room_layout_element (tenant_id, ref_type, ref_id)")

    op.execute(
        """
        CREATE TABLE pms.room_layout_version (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            layout_id uuid NOT NULL,
            version_no integer NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            snapshot jsonb NOT NULL,
            note text,
            created_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_rlv_layout FOREIGN KEY (tenant_id, layout_id)
                REFERENCES pms.room_layout (tenant_id, id) ON DELETE CASCADE,
            CONSTRAINT uq_room_layout_version UNIQUE (tenant_id, layout_id, version_no)
        )
        """
    )
    op.execute("CREATE INDEX ix_room_layout_version_layout ON pms.room_layout_version (tenant_id, layout_id)")

    # Extend accommodation units with building/floor references (additive).
    op.execute("ALTER TABLE pms.accommodation_unit ADD COLUMN IF NOT EXISTS building_id uuid")
    op.execute("ALTER TABLE pms.accommodation_unit ADD COLUMN IF NOT EXISTS floor_id uuid")
    op.execute(
        """
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_unit_building_scope') THEN
                ALTER TABLE pms.accommodation_unit
                ADD CONSTRAINT fk_unit_building_scope
                FOREIGN KEY (tenant_id, property_id, building_id)
                REFERENCES pms.building (tenant_id, property_id, id);
            END IF;
        END $$
        """
    )
    op.execute(
        """
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_unit_floor_scope') THEN
                ALTER TABLE pms.accommodation_unit
                ADD CONSTRAINT fk_unit_floor_scope
                FOREIGN KEY (tenant_id, property_id, floor_id)
                REFERENCES pms.floor (tenant_id, property_id, id);
            END IF;
        END $$
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_unit_building ON pms.accommodation_unit (tenant_id, building_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_unit_floor ON pms.accommodation_unit (tenant_id, floor_id)")

    for table in ["building", "floor", "hotel_facility", "room_layout", "room_layout_element", "room_layout_version"]:
        op.execute(f"ALTER TABLE pms.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE pms.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON pms.{table} "
            f"USING (tenant_id = current_setting('app.tenant_id', true)::uuid) "
            f"WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid)"
        )


def downgrade() -> None:
    op.execute("ALTER TABLE pms.accommodation_unit DROP CONSTRAINT IF EXISTS fk_unit_floor_scope")
    op.execute("ALTER TABLE pms.accommodation_unit DROP CONSTRAINT IF EXISTS fk_unit_building_scope")
    op.execute("DROP INDEX IF EXISTS pms.ix_unit_floor")
    op.execute("DROP INDEX IF EXISTS pms.ix_unit_building")
    op.execute("ALTER TABLE pms.accommodation_unit DROP COLUMN IF EXISTS floor_id")
    op.execute("ALTER TABLE pms.accommodation_unit DROP COLUMN IF EXISTS building_id")
    for table in ["room_layout_version", "room_layout_element", "room_layout", "hotel_facility", "floor", "building"]:
        op.execute(f"DROP TABLE IF EXISTS pms.{table} CASCADE")
