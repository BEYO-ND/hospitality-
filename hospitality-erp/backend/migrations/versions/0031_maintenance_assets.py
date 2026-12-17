"""Maintenance assets, requests, work orders and preventive schedules.

Revision ID: 0031_maintenance_assets
Revises: 0030_operations_foundation
Create Date: 2026-12-17
"""
from alembic import op

revision = "0031_maintenance_assets"
down_revision = "0030_operations_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE operations.maintenance_asset_category (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            parent_category_id uuid,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_maint_category_parent FOREIGN KEY (tenant_id, parent_category_id) REFERENCES operations.maintenance_asset_category (tenant_id, id),
            CONSTRAINT uq_maintenance_asset_category_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_maintenance_asset_category_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_asset_category_no_self_parent CHECK (parent_category_id <> id),
            CONSTRAINT ck_maintenance_asset_category_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_maintenance_asset_category_parent ON operations.maintenance_asset_category (tenant_id, parent_category_id)")
    op.execute("CREATE INDEX ix_maintenance_asset_category_code ON operations.maintenance_asset_category (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE operations.maintenance_asset (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            department_id uuid,
            asset_number varchar(60) NOT NULL,
            category_id uuid NOT NULL,
            name varchar(200) NOT NULL,
            location_reference varchar(200),
            serial_number varchar(120),
            condition_code varchar(30) NOT NULL REFERENCES operations.asset_condition (code),
            installed_at date,
            status varchar(20) NOT NULL DEFAULT 'active',
            finance_asset_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_maint_asset_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_maint_asset_department FOREIGN KEY (tenant_id, property_id, department_id) REFERENCES property.department (tenant_id, property_id, id),
            CONSTRAINT fk_maint_asset_category FOREIGN KEY (tenant_id, category_id) REFERENCES operations.maintenance_asset_category (tenant_id, id),
            CONSTRAINT fk_maint_asset_finance FOREIGN KEY (tenant_id, finance_asset_id) REFERENCES finance.asset (tenant_id, id),
            CONSTRAINT uq_maintenance_asset_number UNIQUE (tenant_id, asset_number),
            CONSTRAINT uq_maintenance_asset_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_maintenance_asset_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_maintenance_asset_status CHECK (status IN ('active', 'inactive', 'disposed'))
        )
        """
    )
    op.execute("CREATE INDEX ix_maintenance_asset_property ON operations.maintenance_asset (tenant_id, property_id, status)")
    op.execute("CREATE INDEX ix_maintenance_asset_category ON operations.maintenance_asset (tenant_id, category_id)")
    op.execute("CREATE INDEX ix_maintenance_asset_finance ON operations.maintenance_asset (tenant_id, finance_asset_id)")

    op.execute(
        """
        CREATE TABLE operations.asset_condition_log (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            asset_id uuid NOT NULL,
            from_code varchar(30) NOT NULL REFERENCES operations.asset_condition (code),
            to_code varchar(30) NOT NULL REFERENCES operations.asset_condition (code),
            reason varchar(120),
            occurred_at timestamptz NOT NULL,
            changed_by uuid NOT NULL REFERENCES identity."user" (id),
            correlation_id uuid,
            CONSTRAINT fk_condition_log_asset FOREIGN KEY (tenant_id, property_id, asset_id) REFERENCES operations.maintenance_asset (tenant_id, property_id, id),
            CONSTRAINT ck_asset_condition_log_change CHECK (from_code <> to_code)
        )
        """
    )
    op.execute("CREATE INDEX ix_asset_condition_log_asset ON operations.asset_condition_log (tenant_id, asset_id, occurred_at)")
    op.execute("CREATE INDEX ix_asset_condition_log_property ON operations.asset_condition_log (tenant_id, property_id, occurred_at)")

    op.execute(
        """
        CREATE TABLE operations.maintenance_request (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            asset_id uuid,
            accommodation_unit_id uuid,
            request_number varchar(60) NOT NULL,
            source_module varchar(40) NOT NULL,
            source_id uuid,
            title varchar(200) NOT NULL,
            description text,
            priority varchar(20) NOT NULL DEFAULT 'normal',
            status varchar(20) NOT NULL DEFAULT 'open',
            requested_at timestamptz NOT NULL,
            requested_by_employee_id uuid,
            assigned_to_employee_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_maint_request_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_maint_request_asset FOREIGN KEY (tenant_id, property_id, asset_id) REFERENCES operations.maintenance_asset (tenant_id, property_id, id),
            CONSTRAINT fk_maint_request_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id) REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT fk_maint_request_requested_by FOREIGN KEY (tenant_id, requested_by_employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_maint_request_assigned_to FOREIGN KEY (tenant_id, assigned_to_employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT uq_maintenance_request_number UNIQUE (tenant_id, property_id, request_number),
            CONSTRAINT uq_maintenance_request_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_maintenance_request_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_maintenance_request_status CHECK (status IN ('draft', 'open', 'assigned', 'in_progress', 'resolved', 'cancelled')),
            CONSTRAINT ck_maintenance_request_priority CHECK (priority IN ('low', 'normal', 'high', 'urgent'))
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_maintenance_request_dedupe ON operations.maintenance_request (tenant_id, source_module, source_id) WHERE source_id IS NOT NULL"
    )
    op.execute("CREATE INDEX ix_maintenance_request_property ON operations.maintenance_request (tenant_id, property_id, status, requested_at)")
    op.execute("CREATE INDEX ix_maintenance_request_asset ON operations.maintenance_request (tenant_id, asset_id)")
    op.execute("CREATE INDEX ix_maintenance_request_unit ON operations.maintenance_request (tenant_id, accommodation_unit_id)")

    op.execute(
        """
        CREATE TABLE operations.work_order (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            work_order_number varchar(60) NOT NULL,
            maintenance_request_id uuid,
            asset_id uuid,
            accommodation_unit_id uuid,
            work_order_type varchar(30) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            priority varchar(20) NOT NULL DEFAULT 'normal',
            assigned_to_employee_id uuid,
            supplier_id uuid,
            scheduled_at timestamptz,
            started_at timestamptz,
            completed_at timestamptz,
            resolution_notes text,
            estimated_cost numeric(18,4) NOT NULL DEFAULT 0,
            total_cost numeric(18,4) NOT NULL DEFAULT 0,
            supplier_invoice_id uuid,
            journal_line_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_work_order_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_work_order_request FOREIGN KEY (tenant_id, property_id, maintenance_request_id) REFERENCES operations.maintenance_request (tenant_id, property_id, id),
            CONSTRAINT fk_work_order_asset FOREIGN KEY (tenant_id, property_id, asset_id) REFERENCES operations.maintenance_asset (tenant_id, property_id, id),
            CONSTRAINT fk_work_order_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id) REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT fk_work_order_employee FOREIGN KEY (tenant_id, assigned_to_employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_work_order_supplier FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id),
            CONSTRAINT fk_work_order_invoice FOREIGN KEY (tenant_id, property_id, supplier_invoice_id) REFERENCES procurement.supplier_invoice (tenant_id, property_id, id),
            CONSTRAINT fk_work_order_journal FOREIGN KEY (tenant_id, journal_line_id) REFERENCES finance.journal_line (tenant_id, id),
            CONSTRAINT uq_work_order_number UNIQUE (tenant_id, property_id, work_order_number),
            CONSTRAINT uq_work_order_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_work_order_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_work_order_costs CHECK (estimated_cost >= 0 AND total_cost >= 0),
            CONSTRAINT ck_work_order_dates CHECK (started_at IS NULL OR scheduled_at IS NULL OR started_at >= scheduled_at - interval '1 day'),
            CONSTRAINT ck_work_order_complete CHECK (status <> 'completed' OR completed_at IS NOT NULL),
            CONSTRAINT ck_work_order_status CHECK (status IN ('draft', 'scheduled', 'in_progress', 'completed', 'cancelled')),
            CONSTRAINT ck_work_order_priority CHECK (priority IN ('low', 'normal', 'high', 'urgent'))
        )
        """
    )
    op.execute("CREATE INDEX ix_work_order_property ON operations.work_order (tenant_id, property_id, status, scheduled_at)")
    op.execute("CREATE INDEX ix_work_order_request ON operations.work_order (tenant_id, maintenance_request_id)")
    op.execute("CREATE INDEX ix_work_order_asset ON operations.work_order (tenant_id, asset_id, completed_at)")
    op.execute("CREATE INDEX ix_work_order_supplier ON operations.work_order (tenant_id, supplier_id)")

    op.execute(
        """
        CREATE TABLE operations.work_order_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            work_order_id uuid NOT NULL,
            line_no integer NOT NULL,
            description varchar(255) NOT NULL,
            labor_hours numeric(10,2),
            labor_rate numeric(18,4),
            part_item_id uuid,
            quantity numeric(12,4),
            unit_cost numeric(18,4),
            line_cost numeric(18,4) NOT NULL,
            stock_movement_id uuid,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_work_order_line_order FOREIGN KEY (tenant_id, property_id, work_order_id) REFERENCES operations.work_order (tenant_id, property_id, id),
            CONSTRAINT fk_work_order_line_item FOREIGN KEY (tenant_id, part_item_id) REFERENCES inventory.item (tenant_id, id),
            CONSTRAINT fk_work_order_line_movement FOREIGN KEY (tenant_id, stock_movement_id) REFERENCES inventory.stock_movement (tenant_id, id),
            CONSTRAINT uq_work_order_line UNIQUE (tenant_id, work_order_id, line_no),
            CONSTRAINT ck_work_order_line_amounts CHECK (
                line_cost >= 0
                AND (labor_hours IS NULL OR labor_hours >= 0)
                AND (labor_rate IS NULL OR labor_rate >= 0)
                AND (quantity IS NULL OR quantity >= 0)
                AND (unit_cost IS NULL OR unit_cost >= 0)
            )
        )
        """
    )
    op.execute("CREATE INDEX ix_work_order_line_order ON operations.work_order_line (tenant_id, work_order_id, line_no)")
    op.execute("CREATE INDEX ix_work_order_line_item ON operations.work_order_line (tenant_id, part_item_id)")
    op.execute("CREATE INDEX ix_work_order_line_movement ON operations.work_order_line (tenant_id, stock_movement_id)")

    op.execute(
        """
        CREATE TABLE operations.maintenance_schedule (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            asset_id uuid,
            accommodation_unit_id uuid,
            schedule_number varchar(60) NOT NULL,
            schedule_type varchar(30) NOT NULL,
            recurrence_rule varchar(30) NOT NULL,
            next_due_date date NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_maint_schedule_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_maint_schedule_asset FOREIGN KEY (tenant_id, property_id, asset_id) REFERENCES operations.maintenance_asset (tenant_id, property_id, id),
            CONSTRAINT fk_maint_schedule_unit FOREIGN KEY (tenant_id, property_id, accommodation_unit_id) REFERENCES pms.accommodation_unit (tenant_id, property_id, id),
            CONSTRAINT uq_maintenance_schedule_number UNIQUE (tenant_id, property_id, schedule_number),
            CONSTRAINT uq_maintenance_schedule_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_maintenance_schedule_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_maintenance_recurrence CHECK (recurrence_rule IN ('daily', 'weekly', 'monthly', 'quarterly', 'annual')),
            CONSTRAINT ck_maintenance_schedule_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_maintenance_schedule_property ON operations.maintenance_schedule (tenant_id, property_id, status, next_due_date)")
    op.execute("CREATE INDEX ix_maintenance_schedule_asset ON operations.maintenance_schedule (tenant_id, asset_id)")
    op.execute("CREATE INDEX ix_maintenance_schedule_unit ON operations.maintenance_schedule (tenant_id, accommodation_unit_id)")

    op.execute(
        """
        CREATE TABLE operations.maintenance_schedule_run (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            maintenance_schedule_id uuid NOT NULL,
            due_date date NOT NULL,
            work_order_id uuid,
            status varchar(20) NOT NULL DEFAULT 'planned',
            generated_at timestamptz,
            notes text,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_schedule_run_schedule FOREIGN KEY (tenant_id, maintenance_schedule_id) REFERENCES operations.maintenance_schedule (tenant_id, id),
            CONSTRAINT fk_schedule_run_order FOREIGN KEY (tenant_id, property_id, work_order_id) REFERENCES operations.work_order (tenant_id, property_id, id),
            CONSTRAINT uq_maintenance_schedule_run UNIQUE (tenant_id, maintenance_schedule_id, due_date),
            CONSTRAINT ck_schedule_run_generated CHECK (status <> 'generated' OR (work_order_id IS NOT NULL AND generated_at IS NOT NULL)),
            CONSTRAINT ck_maintenance_schedule_run_status CHECK (status IN ('planned', 'generated', 'skipped', 'cancelled'))
        )
        """
    )
    op.execute("CREATE INDEX ix_schedule_run_schedule ON operations.maintenance_schedule_run (tenant_id, maintenance_schedule_id, due_date)")
    op.execute("CREATE INDEX ix_schedule_run_work_order ON operations.maintenance_schedule_run (tenant_id, work_order_id)")

    for table in (
        "maintenance_asset_category",
        "maintenance_asset",
        "maintenance_request",
        "work_order",
        "maintenance_schedule",
        "maintenance_schedule_run",
    ):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON operations.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in (
        "maintenance_asset_category",
        "maintenance_asset",
        "asset_condition_log",
        "maintenance_request",
        "work_order",
        "work_order_line",
        "maintenance_schedule",
        "maintenance_schedule_run",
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
        "maintenance_schedule_run",
        "maintenance_schedule",
        "work_order_line",
        "work_order",
        "maintenance_request",
        "asset_condition_log",
        "maintenance_asset",
        "maintenance_asset_category",
    ):
        op.execute(f"DROP TABLE IF EXISTS operations.{table}")
