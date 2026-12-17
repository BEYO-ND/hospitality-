"""HR foundation: employees, contracts, assignments, shifts, attendance.

Revision ID: 0027_hr_foundation
Revises: 0026_finance_tail
Create Date: 2026-12-17
"""
from alembic import op

revision = "0027_hr_foundation"
down_revision = "0026_finance_tail"
branch_labels = None
depends_on = None

ZERO = "'00000000-0000-0000-0000-000000000000'::uuid"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS hr")

    op.execute(
        """
        CREATE TABLE hr.employee (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid,
            department_id uuid,
            employee_number varchar(60) NOT NULL,
            first_name varchar(120) NOT NULL,
            last_name varchar(120) NOT NULL,
            display_name varchar(200) NOT NULL,
            work_email varchar(255),
            hire_date date NOT NULL,
            termination_date date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_employee_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_employee_department FOREIGN KEY (tenant_id, property_id, department_id) REFERENCES property.department (tenant_id, property_id, id),
            CONSTRAINT uq_employee_number UNIQUE (tenant_id, employee_number),
            CONSTRAINT uq_employee_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_employee_dates CHECK (termination_date IS NULL OR termination_date >= hire_date),
            CONSTRAINT ck_employee_termination CHECK (status = 'terminated' OR termination_date IS NULL),
            CONSTRAINT ck_employee_status CHECK (status IN ('active', 'on_leave', 'suspended', 'terminated'))
        )
        """
    )
    op.execute("CREATE UNIQUE INDEX uq_employee_work_email ON hr.employee (tenant_id, work_email) WHERE work_email IS NOT NULL")
    op.execute("CREATE INDEX ix_employee_property ON hr.employee (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_employee_number ON hr.employee (tenant_id, employee_number)")
    op.execute("CREATE INDEX ix_employee_status ON hr.employee (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE hr.position (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            grade varchar(60),
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_position_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_position_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_position_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_position_code ON hr.position (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE hr.employment_contract (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            employee_id uuid NOT NULL,
            contract_number varchar(60) NOT NULL,
            position_id uuid,
            contract_type varchar(30) NOT NULL,
            start_date date NOT NULL,
            end_date date,
            work_hours_per_week numeric(8,2),
            base_salary_amount numeric(18,4) NOT NULL,
            pay_frequency varchar(20) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_contract_employee FOREIGN KEY (tenant_id, employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_contract_position FOREIGN KEY (tenant_id, position_id) REFERENCES hr.position (tenant_id, id),
            CONSTRAINT uq_employment_contract_number UNIQUE (tenant_id, employee_id, contract_number),
            CONSTRAINT uq_employment_contract_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_contract_dates CHECK (end_date IS NULL OR end_date >= start_date),
            CONSTRAINT ck_contract_amounts CHECK (base_salary_amount >= 0 AND (work_hours_per_week IS NULL OR work_hours_per_week >= 0)),
            CONSTRAINT ck_contract_status CHECK (status IN ('draft', 'active', 'expired', 'terminated'))
        )
        """
    )
    op.execute("CREATE UNIQUE INDEX uq_employee_active_contract ON hr.employment_contract (tenant_id, employee_id) WHERE status = 'active'")
    op.execute("CREATE INDEX ix_contract_employee ON hr.employment_contract (tenant_id, employee_id, start_date)")
    op.execute("CREATE INDEX ix_contract_position ON hr.employment_contract (tenant_id, position_id)")

    op.execute(
        """
        CREATE TABLE hr.employee_assignment (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            employee_id uuid NOT NULL,
            property_id uuid NOT NULL,
            department_id uuid,
            position_id uuid,
            cost_center_id uuid,
            assignment_type varchar(20) NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_assignment_employee FOREIGN KEY (tenant_id, employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_assignment_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_assignment_department FOREIGN KEY (tenant_id, property_id, department_id) REFERENCES property.department (tenant_id, property_id, id),
            CONSTRAINT fk_assignment_position FOREIGN KEY (tenant_id, position_id) REFERENCES hr.position (tenant_id, id),
            CONSTRAINT fk_assignment_cost_center FOREIGN KEY (tenant_id, cost_center_id) REFERENCES finance.cost_center (tenant_id, id),
            CONSTRAINT uq_employee_assignment_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_assignment_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_assignment_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_employee_assignment ON hr.employee_assignment (tenant_id, employee_id, property_id, COALESCE(department_id, {ZERO}), COALESCE(position_id, {ZERO}), effective_from)"
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_employee_primary_assignment ON hr.employee_assignment (tenant_id, employee_id) WHERE assignment_type = 'primary' AND status = 'active'"
    )
    op.execute("CREATE INDEX ix_assignment_employee ON hr.employee_assignment (tenant_id, employee_id, effective_from)")
    op.execute("CREATE INDEX ix_assignment_property ON hr.employee_assignment (tenant_id, property_id, effective_from)")
    op.execute("CREATE INDEX ix_assignment_cost_center ON hr.employee_assignment (tenant_id, cost_center_id)")

    op.execute(
        """
        CREATE TABLE hr.shift (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            department_id uuid,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            start_time time NOT NULL,
            end_time time NOT NULL,
            break_minutes integer NOT NULL DEFAULT 0,
            grace_minutes integer NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_shift_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_shift_department FOREIGN KEY (tenant_id, property_id, department_id) REFERENCES property.department (tenant_id, property_id, id),
            CONSTRAINT uq_shift_code UNIQUE (tenant_id, property_id, code),
            CONSTRAINT uq_shift_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_shift_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_shift_time CHECK (start_time <> end_time),
            CONSTRAINT ck_shift_minutes CHECK (break_minutes >= 0 AND grace_minutes >= 0),
            CONSTRAINT ck_shift_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_shift_property ON hr.shift (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_shift_code ON hr.shift (tenant_id, property_id, code)")

    op.execute(
        """
        CREATE TABLE hr.shift_assignment (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            employee_id uuid NOT NULL,
            shift_id uuid NOT NULL,
            department_id uuid,
            recurrence_rule varchar(80) NOT NULL DEFAULT 'none',
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_shift_assignment_employee FOREIGN KEY (tenant_id, employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_shift_assignment_shift FOREIGN KEY (tenant_id, property_id, shift_id) REFERENCES hr.shift (tenant_id, property_id, id),
            CONSTRAINT fk_shift_assignment_department FOREIGN KEY (tenant_id, property_id, department_id) REFERENCES property.department (tenant_id, property_id, id),
            CONSTRAINT uq_shift_assignment UNIQUE (tenant_id, employee_id, shift_id, effective_from),
            CONSTRAINT uq_shift_assignment_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_shift_assignment_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_recurrence_rule CHECK (recurrence_rule IN ('none', 'daily', 'weekly', 'specific_dates')),
            CONSTRAINT ck_shift_assignment_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_shift_assignment_employee ON hr.shift_assignment (tenant_id, employee_id, effective_from)")
    op.execute("CREATE INDEX ix_shift_assignment_shift ON hr.shift_assignment (tenant_id, property_id, shift_id)")

    op.execute(
        """
        CREATE TABLE hr.attendance_record (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            employee_id uuid NOT NULL,
            shift_id uuid,
            work_date date NOT NULL,
            clock_in_at timestamptz,
            clock_out_at timestamptz,
            break_minutes numeric(8,2) NOT NULL DEFAULT 0,
            hours_worked numeric(8,2) NOT NULL DEFAULT 0,
            overtime_hours numeric(8,2) NOT NULL DEFAULT 0,
            source varchar(20) NOT NULL DEFAULT 'manual',
            status varchar(20) NOT NULL DEFAULT 'open',
            replaced_by_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_attendance_employee FOREIGN KEY (tenant_id, employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_attendance_shift FOREIGN KEY (tenant_id, property_id, shift_id) REFERENCES hr.shift (tenant_id, property_id, id),
            CONSTRAINT fk_attendance_replaced FOREIGN KEY (tenant_id, replaced_by_id) REFERENCES hr.attendance_record (tenant_id, id),
            CONSTRAINT uq_attendance_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_attendance_times CHECK (clock_out_at IS NULL OR clock_in_at IS NULL OR clock_out_at >= clock_in_at),
            CONSTRAINT ck_attendance_hours CHECK (hours_worked >= 0 AND overtime_hours >= 0 AND break_minutes >= 0),
            CONSTRAINT ck_attendance_no_self_replace CHECK (replaced_by_id <> id),
            CONSTRAINT ck_attendance_status CHECK (status IN ('open', 'completed', 'corrected', 'replaced'))
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_attendance ON hr.attendance_record (tenant_id, employee_id, work_date, COALESCE(shift_id, {ZERO}))"
    )
    op.execute("CREATE INDEX ix_attendance_employee ON hr.attendance_record (tenant_id, employee_id, work_date)")
    op.execute("CREATE INDEX ix_attendance_property ON hr.attendance_record (tenant_id, property_id, work_date)")
    op.execute("CREATE INDEX ix_attendance_shift ON hr.attendance_record (tenant_id, shift_id, work_date)")

    for table in ("employee", "position", "employment_contract", "employee_assignment", "shift", "shift_assignment", "attendance_record"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON hr.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )
        op.execute(f"ALTER TABLE hr.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE hr.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON hr.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in ("attendance_record", "shift_assignment", "shift", "employee_assignment", "employment_contract", "position", "employee"):
        op.execute(f"DROP TABLE IF EXISTS hr.{table}")
    op.execute("DROP SCHEMA IF EXISTS hr")
