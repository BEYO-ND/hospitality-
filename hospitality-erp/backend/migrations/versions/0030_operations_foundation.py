"""Housekeeping and maintenance foundation.

Revision ID: 0030_operations_foundation
Revises: 0029_hr_leave_payroll
Create Date: 2026-12-17
"""
from alembic import op

revision = "0030_operations_foundation"
down_revision = "0029_hr_leave_payroll"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS operations")

    op.execute(
        """
        CREATE TABLE operations.housekeeping_status (
            code varchar(30) PRIMARY KEY,
            name varchar(80) NOT NULL,
            is_available boolean NOT NULL,
            sort_order integer NOT NULL,
            CONSTRAINT ck_housekeeping_status_availability CHECK ((code IN ('clean', 'inspected')) = is_available)
        )
        """
    )
    op.execute(
        """
        INSERT INTO operations.housekeeping_status (code, name, is_available, sort_order) VALUES
          ('clean', 'Clean', true, 1),
          ('dirty', 'Dirty', false, 2),
          ('in_progress', 'In progress', false, 3),
          ('inspected', 'Inspected', true, 4),
          ('out_of_order', 'Out of order', false, 5)
        """
    )

    op.execute(
        """
        CREATE TABLE operations.asset_condition (
            code varchar(30) PRIMARY KEY,
            name varchar(80) NOT NULL,
            is_operational boolean NOT NULL,
            sort_order integer NOT NULL,
            CONSTRAINT ck_asset_condition_operational CHECK ((code <> 'out_of_service') = is_operational)
        )
        """
    )
    op.execute(
        """
        INSERT INTO operations.asset_condition (code, name, is_operational, sort_order) VALUES
          ('good', 'Good', true, 1),
          ('fair', 'Fair', true, 2),
          ('poor', 'Poor', true, 3),
          ('out_of_service', 'Out of service', false, 4)
        """
    )

    op.execute(
        """
        CREATE TABLE operations.room_status (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            accommodation_unit_id uuid NOT NULL,
            status_code varchar(30) NOT NULL REFERENCES operations.housekeeping_status (code),
            status_changed_at timestamptz NOT NULL,
            source varchar(30) NOT NULL DEFAULT 'housekeeping',
            notes text,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_room_status_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_room_status_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id) REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT uq_room_status UNIQUE (tenant_id, property_id, accommodation_unit_id),
            CONSTRAINT uq_room_status_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_room_status_source CHECK (source IN ('housekeeping', 'pms', 'maintenance', 'manual'))
        )
        """
    )
    op.execute("CREATE INDEX ix_room_status_property ON operations.room_status (tenant_id, property_id, status_code)")
    op.execute("CREATE INDEX ix_room_status_unit ON operations.room_status (tenant_id, accommodation_unit_id)")

    op.execute(
        """
        CREATE TABLE operations.room_status_log (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            accommodation_unit_id uuid NOT NULL,
            room_status_id uuid NOT NULL,
            from_code varchar(30) NOT NULL REFERENCES operations.housekeeping_status (code),
            to_code varchar(30) NOT NULL REFERENCES operations.housekeeping_status (code),
            reason varchar(120),
            occurred_at timestamptz NOT NULL,
            changed_by uuid NOT NULL REFERENCES identity."user" (id),
            correlation_id uuid,
            CONSTRAINT fk_status_log_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_status_log_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id) REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT fk_status_log_status FOREIGN KEY (tenant_id, room_status_id) REFERENCES operations.room_status (tenant_id, id),
            CONSTRAINT ck_room_status_log_change CHECK (from_code <> to_code)
        )
        """
    )
    op.execute("CREATE INDEX ix_room_status_log_unit ON operations.room_status_log (tenant_id, accommodation_unit_id, occurred_at)")
    op.execute("CREATE INDEX ix_room_status_log_status ON operations.room_status_log (tenant_id, room_status_id, occurred_at)")

    op.execute(
        """
        CREATE TABLE operations.housekeeping_task_type (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            default_duration_minutes integer NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_housekeeping_task_type_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_housekeeping_task_type_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_task_type_duration CHECK (default_duration_minutes >= 0),
            CONSTRAINT ck_housekeeping_task_type_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_housekeeping_task_type_code ON operations.housekeeping_task_type (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE operations.housekeeping_schedule (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            accommodation_unit_id uuid,
            accommodation_category_id uuid,
            task_type_id uuid NOT NULL,
            schedule_number varchar(60) NOT NULL,
            recurrence_rule varchar(30) NOT NULL,
            preferred_time time,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_schedule_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_schedule_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id) REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT fk_schedule_category FOREIGN KEY (tenant_id, accommodation_category_id) REFERENCES pms.accommodation_category (tenant_id, id),
            CONSTRAINT fk_schedule_task_type FOREIGN KEY (tenant_id, task_type_id) REFERENCES operations.housekeeping_task_type (tenant_id, id),
            CONSTRAINT uq_housekeeping_schedule_number UNIQUE (tenant_id, property_id, schedule_number),
            CONSTRAINT uq_housekeeping_schedule_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_schedule_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_housekeeping_recurrence CHECK (recurrence_rule IN ('daily', 'weekly', 'on_checkout', 'on_request', 'none')),
            CONSTRAINT ck_housekeeping_schedule_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_housekeeping_schedule_property ON operations.housekeeping_schedule (tenant_id, property_id, effective_from)")
    op.execute("CREATE INDEX ix_housekeeping_schedule_unit ON operations.housekeeping_schedule (tenant_id, accommodation_unit_id)")
    op.execute("CREATE INDEX ix_housekeeping_schedule_type ON operations.housekeeping_schedule (tenant_id, task_type_id)")

    op.execute(
        """
        CREATE TABLE operations.housekeeping_task (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            accommodation_unit_id uuid NOT NULL,
            task_type_id uuid NOT NULL,
            schedule_id uuid,
            task_number varchar(60) NOT NULL,
            source varchar(30) NOT NULL,
            source_id uuid,
            status varchar(20) NOT NULL DEFAULT 'pending',
            priority varchar(20) NOT NULL DEFAULT 'normal',
            due_at timestamptz,
            started_at timestamptz,
            completed_at timestamptz,
            assigned_to_employee_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_task_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_task_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id) REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT fk_task_type FOREIGN KEY (tenant_id, task_type_id) REFERENCES operations.housekeeping_task_type (tenant_id, id),
            CONSTRAINT fk_task_schedule FOREIGN KEY (tenant_id, schedule_id) REFERENCES operations.housekeeping_schedule (tenant_id, id),
            CONSTRAINT fk_task_employee FOREIGN KEY (tenant_id, assigned_to_employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT uq_housekeeping_task_number UNIQUE (tenant_id, property_id, task_number),
            CONSTRAINT uq_housekeeping_task_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_task_times CHECK (started_at IS NULL OR due_at IS NULL OR started_at >= due_at - interval '1 day'),
            CONSTRAINT ck_task_complete CHECK (status <> 'completed' OR completed_at IS NOT NULL),
            CONSTRAINT ck_housekeeping_task_status CHECK (status IN ('pending', 'assigned', 'in_progress', 'completed', 'cancelled')),
            CONSTRAINT ck_task_priority CHECK (priority IN ('low', 'normal', 'high', 'urgent'))
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_housekeeping_task_dedupe ON operations.housekeeping_task (tenant_id, source, source_id, task_type_id) WHERE source_id IS NOT NULL"
    )
    op.execute("CREATE INDEX ix_housekeeping_task_property ON operations.housekeeping_task (tenant_id, property_id, status, due_at)")
    op.execute("CREATE INDEX ix_housekeeping_task_unit ON operations.housekeeping_task (tenant_id, accommodation_unit_id, created_at)")
    op.execute("CREATE INDEX ix_housekeeping_task_assignee ON operations.housekeeping_task (tenant_id, assigned_to_employee_id, due_at)")

    op.execute(
        """
        CREATE TABLE operations.room_inspection (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            accommodation_unit_id uuid NOT NULL,
            housekeeping_task_id uuid,
            inspection_number varchar(60) NOT NULL,
            inspector_employee_id uuid,
            inspected_at timestamptz,
            result varchar(20) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            notes text,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_inspection_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_inspection_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id) REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT fk_inspection_task FOREIGN KEY (tenant_id, housekeeping_task_id) REFERENCES operations.housekeeping_task (tenant_id, id),
            CONSTRAINT fk_inspection_employee FOREIGN KEY (tenant_id, inspector_employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT uq_room_inspection_number UNIQUE (tenant_id, property_id, inspection_number),
            CONSTRAINT uq_room_inspection_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_inspection_complete CHECK (status <> 'completed' OR inspected_at IS NOT NULL),
            CONSTRAINT ck_inspection_result CHECK (result IN ('pass', 'fail', 'conditional')),
            CONSTRAINT ck_room_inspection_status CHECK (status IN ('draft', 'completed'))
        )
        """
    )
    op.execute("CREATE INDEX ix_room_inspection_unit ON operations.room_inspection (tenant_id, accommodation_unit_id, inspected_at)")
    op.execute("CREATE INDEX ix_room_inspection_task ON operations.room_inspection (tenant_id, housekeeping_task_id)")

    op.execute(
        """
        CREATE TABLE operations.room_inspection_item (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            room_inspection_id uuid NOT NULL,
            line_no integer NOT NULL,
            item_name varchar(160) NOT NULL,
            result varchar(20) NOT NULL,
            notes text,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_item_inspection FOREIGN KEY (tenant_id, room_inspection_id) REFERENCES operations.room_inspection (tenant_id, id),
            CONSTRAINT uq_room_inspection_item UNIQUE (tenant_id, room_inspection_id, line_no),
            CONSTRAINT ck_inspection_item_result CHECK (result IN ('pass', 'fail', 'not_applicable'))
        )
        """
    )
    op.execute("CREATE INDEX ix_inspection_item_inspection ON operations.room_inspection_item (tenant_id, room_inspection_id, line_no)")

    for table in (
        "room_status",
        "housekeeping_task_type",
        "housekeeping_schedule",
        "housekeeping_task",
        "room_inspection",
    ):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON operations.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in (
        "room_status",
        "room_status_log",
        "housekeeping_task_type",
        "housekeeping_schedule",
        "housekeeping_task",
        "room_inspection",
        "room_inspection_item",
    ):
        op.execute(f"ALTER TABLE operations.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE operations.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON operations.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in (
        "room_inspection_item",
        "room_inspection",
        "housekeeping_task",
        "housekeeping_schedule",
        "housekeeping_task_type",
        "room_status_log",
        "room_status",
        "asset_condition",
        "housekeeping_status",
    ):
        op.execute(f"DROP TABLE IF EXISTS operations.{table}")
    op.execute("DROP SCHEMA IF EXISTS operations")
