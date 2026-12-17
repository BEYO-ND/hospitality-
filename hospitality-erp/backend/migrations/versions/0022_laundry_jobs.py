"""Laundry jobs, condition logs and exceptions.

Revision ID: 0022_laundry_jobs
Revises: 0021_laundry_master
Create Date: 2026-12-17
"""
from alembic import op

revision = "0022_laundry_jobs"
down_revision = "0021_laundry_master"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE laundry.job (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            provider_id uuid,
            supplier_invoice_id uuid,
            job_number varchar(40) NOT NULL,
            service_mode varchar(20) NOT NULL,
            job_type varchar(30) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            collected_at timestamptz,
            dispatch_at timestamptz,
            expected_at timestamptz,
            received_at timestamptz,
            completed_at timestamptz,
            total_cost numeric(18,4) NOT NULL DEFAULT 0,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_laundry_job_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_laundry_job_provider FOREIGN KEY (tenant_id, provider_id) REFERENCES laundry.provider (tenant_id, id),
            CONSTRAINT fk_laundry_job_invoice FOREIGN KEY (tenant_id, property_id, supplier_invoice_id) REFERENCES procurement.supplier_invoice (tenant_id, property_id, id),
            CONSTRAINT uq_laundry_job_number UNIQUE (tenant_id, property_id, job_number),
            CONSTRAINT uq_laundry_job_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_job_provider CHECK (
                (service_mode = 'outsourced' AND provider_id IS NOT NULL)
                OR (service_mode = 'internal' AND provider_id IS NULL)
            ),
            CONSTRAINT ck_job_dispatch CHECK (dispatch_at IS NULL OR collected_at IS NULL OR dispatch_at >= collected_at),
            CONSTRAINT ck_job_receive CHECK (received_at IS NULL OR dispatch_at IS NULL OR received_at >= dispatch_at),
            CONSTRAINT ck_job_cost CHECK (total_cost >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_laundry_job_property ON laundry.job (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_laundry_job_provider ON laundry.job (tenant_id, provider_id)")
    op.execute("CREATE INDEX ix_laundry_job_status ON laundry.job (tenant_id, status, created_at)")

    op.execute(
        """
        CREATE TABLE laundry.job_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            job_id uuid NOT NULL,
            linen_type_id uuid NOT NULL,
            linen_batch_id uuid,
            condition_code varchar(30) NOT NULL REFERENCES laundry.linen_condition (code),
            stock_movement_id uuid,
            quantity numeric(18,4) NOT NULL,
            unit_cost numeric(18,4) NOT NULL DEFAULT 0,
            total_cost numeric(18,4) NOT NULL DEFAULT 0,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_job_line_job FOREIGN KEY (tenant_id, property_id, job_id) REFERENCES laundry.job (tenant_id, property_id, id),
            CONSTRAINT fk_job_line_type FOREIGN KEY (tenant_id, linen_type_id) REFERENCES laundry.linen_type (tenant_id, id),
            CONSTRAINT fk_job_line_batch FOREIGN KEY (tenant_id, property_id, linen_batch_id) REFERENCES laundry.linen_batch (tenant_id, property_id, id),
            CONSTRAINT fk_job_line_movement FOREIGN KEY (tenant_id, stock_movement_id) REFERENCES inventory.stock_movement (tenant_id, id),
            CONSTRAINT uq_laundry_job_line_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_job_line_amounts CHECK (quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_laundry_job_line_job ON laundry.job_line (tenant_id, job_id)")
    op.execute("CREATE INDEX ix_laundry_job_line_type ON laundry.job_line (tenant_id, linen_type_id)")
    op.execute("CREATE INDEX ix_laundry_job_line_batch ON laundry.job_line (tenant_id, linen_batch_id)")

    op.execute(
        """
        CREATE TABLE laundry.job_event (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            job_id uuid NOT NULL,
            event_type varchar(40) NOT NULL,
            details jsonb,
            correlation_id uuid,
            recorded_by uuid NOT NULL REFERENCES identity."user" (id),
            occurred_at timestamptz NOT NULL,
            CONSTRAINT fk_job_event_job FOREIGN KEY (tenant_id, property_id, job_id) REFERENCES laundry.job (tenant_id, property_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_laundry_job_event_job ON laundry.job_event (tenant_id, job_id, occurred_at)")

    op.execute(
        """
        CREATE TABLE laundry.linen_condition_log (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            linen_batch_id uuid NOT NULL,
            job_line_id uuid,
            from_code varchar(30) NOT NULL REFERENCES laundry.linen_condition (code),
            to_code varchar(30) NOT NULL REFERENCES laundry.linen_condition (code),
            quantity numeric(18,4) NOT NULL,
            reason varchar(120),
            changed_by uuid NOT NULL REFERENCES identity."user" (id),
            changed_at timestamptz NOT NULL,
            CONSTRAINT fk_condition_log_batch FOREIGN KEY (tenant_id, property_id, linen_batch_id) REFERENCES laundry.linen_batch (tenant_id, property_id, id),
            CONSTRAINT fk_condition_log_line FOREIGN KEY (tenant_id, property_id, job_line_id) REFERENCES laundry.job_line (tenant_id, property_id, id),
            CONSTRAINT ck_linen_condition_log_change CHECK (from_code <> to_code)
        )
        """
    )
    op.execute("CREATE INDEX ix_linen_condition_log_batch ON laundry.linen_condition_log (tenant_id, linen_batch_id, changed_at)")
    op.execute("CREATE INDEX ix_linen_condition_log_line ON laundry.linen_condition_log (tenant_id, job_line_id)")

    op.execute(
        """
        CREATE TABLE laundry.linen_exception (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            linen_batch_id uuid,
            job_line_id uuid,
            replacement_linen_type_id uuid,
            stock_movement_id uuid,
            finance_journal_line_id uuid,
            exception_type varchar(40) NOT NULL,
            quantity numeric(18,4) NOT NULL,
            cost_amount numeric(18,4) NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'open',
            occurred_at timestamptz NOT NULL,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_exception_batch FOREIGN KEY (tenant_id, property_id, linen_batch_id) REFERENCES laundry.linen_batch (tenant_id, property_id, id),
            CONSTRAINT fk_exception_line FOREIGN KEY (tenant_id, property_id, job_line_id) REFERENCES laundry.job_line (tenant_id, property_id, id),
            CONSTRAINT fk_exception_replacement FOREIGN KEY (tenant_id, replacement_linen_type_id) REFERENCES laundry.linen_type (tenant_id, id),
            CONSTRAINT fk_exception_movement FOREIGN KEY (tenant_id, stock_movement_id) REFERENCES inventory.stock_movement (tenant_id, id)
            -- finance_journal_line_id -> finance.journal_line is added with the finance schema.
        )
        """
    )
    op.execute("CREATE INDEX ix_linen_exception_property ON laundry.linen_exception (tenant_id, property_id, occurred_at)")
    op.execute("CREATE INDEX ix_linen_exception_status ON laundry.linen_exception (tenant_id, status)")

    for table in ("job", "linen_exception"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON laundry.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )

    for table in ("job", "job_line", "job_event", "linen_condition_log", "linen_exception"):
        op.execute(f"ALTER TABLE laundry.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE laundry.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON laundry.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in ("linen_exception", "linen_condition_log", "job_event", "job_line", "job"):
        op.execute(f"DROP TABLE IF EXISTS laundry.{table}")
