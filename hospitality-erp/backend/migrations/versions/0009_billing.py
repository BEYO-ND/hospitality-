"""SaaS billing ledger.

Revision ID: 0009_billing
Revises: 0008_subscription
Create Date: 2026-12-17
"""
from alembic import op

revision = "0009_billing"
down_revision = "0008_subscription"
branch_labels = None
depends_on = None

ZERO = "'00000000-0000-0000-0000-000000000000'::uuid"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS billing")

    op.execute(
        """
        CREATE TABLE billing.billing_period (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            year integer NOT NULL,
            month integer NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'open',
            locked_at timestamptz,
            closed_at timestamptz,
            closed_by uuid REFERENCES identity."user" (id),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_billing_period UNIQUE (tenant_id, year, month),
            CONSTRAINT uq_billing_period_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_billing_period_month CHECK (month BETWEEN 1 AND 12),
            CONSTRAINT ck_billing_period_lock CHECK (status <> 'locked' OR locked_at IS NOT NULL),
            CONSTRAINT ck_billing_period_close CHECK (status <> 'closed' OR (closed_at IS NOT NULL AND closed_by IS NOT NULL)),
            CONSTRAINT ck_billing_period_status CHECK (status IN ('open', 'locked', 'closed'))
        )
        """
    )
    op.execute("CREATE INDEX ix_billing_period_tenant ON billing.billing_period (tenant_id, year, month)")

    op.execute(
        """
        CREATE TABLE billing.usage_rate (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            metric_id uuid NOT NULL REFERENCES platform.usage_metric (id),
            property_id uuid,
            unit_price_amount numeric(18,4) NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_usage_rate_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT fk_usage_rate_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT ck_usage_rate_amount CHECK (unit_price_amount >= 0),
            CONSTRAINT ck_usage_rate_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_usage_rate_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_usage_rate ON billing.usage_rate (tenant_id, metric_id, COALESCE(property_id, {ZERO}), effective_from)"
    )
    op.execute("CREATE INDEX ix_usage_rate_metric ON billing.usage_rate (tenant_id, metric_id, effective_from)")
    op.execute("CREATE INDEX ix_usage_rate_property ON billing.usage_rate (tenant_id, property_id)")

    op.execute(
        """
        CREATE TABLE billing.usage_record (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            billing_period_id uuid NOT NULL,
            metric_id uuid NOT NULL REFERENCES platform.usage_metric (id),
            property_id uuid,
            event_id uuid NOT NULL,
            event_type varchar(120) NOT NULL,
            aggregate_type varchar(80) NOT NULL,
            aggregate_id uuid NOT NULL,
            occurred_at timestamptz NOT NULL,
            quantity numeric(18,4) NOT NULL DEFAULT 1,
            unit varchar(40) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'captured',
            exclusion_reason text,
            created_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_usage_record_period FOREIGN KEY (tenant_id, billing_period_id) REFERENCES billing.billing_period (tenant_id, id),
            CONSTRAINT fk_usage_record_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            -- event_id -> integrations.outbox_event(tenant_id, event_id): FK added with the integrations schema (C15).
            CONSTRAINT uq_usage_record_event UNIQUE (tenant_id, event_id),
            CONSTRAINT uq_usage_record_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_usage_record_quantity CHECK (quantity > 0),
            CONSTRAINT ck_usage_record_exclude CHECK (status <> 'excluded' OR exclusion_reason IS NOT NULL),
            CONSTRAINT ck_usage_record_status CHECK (status IN ('captured', 'aggregated', 'billed', 'excluded', 'credited'))
        )
        """
    )
    op.execute("CREATE INDEX ix_usage_record_event ON billing.usage_record (tenant_id, event_id)")
    op.execute("CREATE INDEX ix_usage_record_period_metric ON billing.usage_record (tenant_id, billing_period_id, metric_id)")
    op.execute("CREATE INDEX ix_usage_record_property ON billing.usage_record (tenant_id, property_id, occurred_at)")

    op.execute(
        """
        CREATE TABLE billing.usage_summary (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            billing_period_id uuid NOT NULL,
            metric_id uuid NOT NULL REFERENCES platform.usage_metric (id),
            property_id uuid,
            usage_rate_id uuid NOT NULL,
            event_count integer NOT NULL DEFAULT 0,
            quantity numeric(18,4) NOT NULL DEFAULT 0,
            unit varchar(40) NOT NULL,
            rate_snapshot numeric(18,4) NOT NULL,
            amount numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            finalized_at timestamptz,
            billed_at timestamptz,
            created_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_usage_summary_period FOREIGN KEY (tenant_id, billing_period_id) REFERENCES billing.billing_period (tenant_id, id),
            CONSTRAINT fk_usage_summary_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_usage_summary_rate FOREIGN KEY (tenant_id, usage_rate_id) REFERENCES billing.usage_rate (tenant_id, id),
            CONSTRAINT uq_usage_summary_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_usage_summary_totals CHECK (event_count >= 0 AND quantity >= 0 AND rate_snapshot >= 0 AND amount >= 0),
            CONSTRAINT ck_usage_summary_finalize CHECK (status IN ('draft', 'finalized', 'billed', 'credited')),
            CONSTRAINT ck_usage_summary_billed CHECK (status NOT IN ('billed', 'credited') OR (finalized_at IS NOT NULL AND billed_at IS NOT NULL))
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_usage_summary ON billing.usage_summary (tenant_id, billing_period_id, COALESCE(property_id, {ZERO}), metric_id)"
    )
    op.execute("CREATE INDEX ix_usage_summary_period ON billing.usage_summary (tenant_id, billing_period_id, status)")
    op.execute("CREATE INDEX ix_usage_summary_metric ON billing.usage_summary (tenant_id, metric_id, billing_period_id)")
    op.execute("CREATE INDEX ix_usage_summary_property ON billing.usage_summary (tenant_id, property_id, billing_period_id)")

    op.execute(
        """
        CREATE TABLE billing.saas_tax_rule (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(40) NOT NULL,
            name varchar(120) NOT NULL,
            rate numeric(12,6) NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_saas_tax_rule UNIQUE (tenant_id, code, effective_from),
            CONSTRAINT uq_saas_tax_rule_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_saas_tax_rate CHECK (rate >= 0),
            CONSTRAINT ck_saas_tax_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_saas_tax_rule_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_saas_tax_rule_code ON billing.saas_tax_rule (tenant_id, code, effective_from)")

    op.execute(
        """
        CREATE TABLE billing.saas_invoice (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            subscription_id uuid NOT NULL,
            billing_period_id uuid NOT NULL,
            invoice_number varchar(60) NOT NULL,
            invoice_type varchar(30) NOT NULL DEFAULT 'regular',
            issue_date date NOT NULL,
            due_date date,
            subtotal_amount numeric(18,4) NOT NULL,
            tax_amount numeric(18,4) NOT NULL DEFAULT 0,
            total_amount numeric(18,4) NOT NULL,
            amount_paid numeric(18,4) NOT NULL DEFAULT 0,
            balance_amount numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            issued_at timestamptz,
            paid_at timestamptz,
            voided_at timestamptz,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_saas_invoice_subscription FOREIGN KEY (tenant_id, subscription_id) REFERENCES tenancy.subscription (tenant_id, id),
            CONSTRAINT fk_saas_invoice_period FOREIGN KEY (tenant_id, billing_period_id) REFERENCES billing.billing_period (tenant_id, id),
            CONSTRAINT uq_saas_invoice_number UNIQUE (tenant_id, invoice_number),
            CONSTRAINT uq_saas_invoice_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_saas_invoice_scope_id UNIQUE (tenant_id, billing_period_id, id),
            CONSTRAINT ck_saas_invoice_type CHECK (invoice_type IN ('regular', 'adjustment', 'credit')),
            CONSTRAINT ck_saas_invoice_dates CHECK (due_date IS NULL OR due_date >= issue_date),
            CONSTRAINT ck_saas_invoice_amounts CHECK (
                subtotal_amount >= 0 AND tax_amount >= 0 AND amount_paid >= 0
                AND total_amount = subtotal_amount + tax_amount
                AND balance_amount = total_amount - amount_paid AND balance_amount >= 0
            ),
            CONSTRAINT ck_saas_invoice_issue CHECK (status = 'draft' OR issued_at IS NOT NULL),
            CONSTRAINT ck_saas_invoice_paid CHECK (status <> 'paid' OR (paid_at IS NOT NULL AND balance_amount = 0)),
            CONSTRAINT ck_saas_invoice_void CHECK (status <> 'void' OR voided_at IS NOT NULL),
            CONSTRAINT ck_saas_invoice_status CHECK (status IN ('draft', 'issued', 'partially_paid', 'paid', 'overdue', 'void', 'written_off'))
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_saas_regular_invoice_period ON billing.saas_invoice (tenant_id, subscription_id, billing_period_id) WHERE invoice_type = 'regular'"
    )
    op.execute("CREATE INDEX ix_saas_invoice_period ON billing.saas_invoice (tenant_id, billing_period_id, status)")
    op.execute("CREATE INDEX ix_saas_invoice_subscription ON billing.saas_invoice (tenant_id, subscription_id, issue_date)")
    op.execute("CREATE INDEX ix_saas_invoice_status ON billing.saas_invoice (tenant_id, status, due_date)")

    op.execute(
        """
        CREATE TABLE billing.saas_invoice_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            invoice_id uuid NOT NULL,
            line_no integer NOT NULL,
            line_type varchar(30) NOT NULL,
            description varchar(255) NOT NULL,
            quantity numeric(18,4) NOT NULL DEFAULT 1,
            unit_rate numeric(18,4) NOT NULL,
            amount numeric(18,4) NOT NULL,
            tax_rule_id uuid,
            tax_rate numeric(12,6) NOT NULL DEFAULT 0,
            tax_amount numeric(18,4) NOT NULL DEFAULT 0,
            source_property_id uuid,
            source_module_id uuid REFERENCES platform.module (id),
            usage_summary_id uuid,
            service_start_date date,
            service_end_date date,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_invoice_line_invoice FOREIGN KEY (tenant_id, invoice_id) REFERENCES billing.saas_invoice (tenant_id, id),
            CONSTRAINT fk_invoice_line_tax FOREIGN KEY (tenant_id, tax_rule_id) REFERENCES billing.saas_tax_rule (tenant_id, id),
            CONSTRAINT fk_invoice_line_property FOREIGN KEY (tenant_id, source_property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_invoice_line_usage FOREIGN KEY (tenant_id, usage_summary_id) REFERENCES billing.usage_summary (tenant_id, id),
            CONSTRAINT uq_saas_invoice_line_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_saas_invoice_line UNIQUE (tenant_id, invoice_id, line_no),
            CONSTRAINT ck_saas_invoice_line_type CHECK (line_type IN ('base', 'property_fee', 'module_fee', 'usage', 'usage_adjustment', 'credit', 'manual_adjustment')),
            CONSTRAINT ck_saas_invoice_line_totals CHECK (quantity >= 0 AND unit_rate >= 0 AND tax_rate >= 0 AND tax_amount >= 0),
            CONSTRAINT ck_saas_invoice_line_service_dates CHECK (service_end_date IS NULL OR service_start_date IS NULL OR service_end_date >= service_start_date)
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_invoice_usage_summary ON billing.saas_invoice_line (tenant_id, usage_summary_id) WHERE line_type = 'usage'"
    )
    op.execute("CREATE INDEX ix_saas_invoice_line_invoice ON billing.saas_invoice_line (tenant_id, invoice_id, line_no)")
    op.execute("CREATE INDEX ix_saas_invoice_line_property ON billing.saas_invoice_line (tenant_id, source_property_id)")
    op.execute("CREATE INDEX ix_saas_invoice_line_usage ON billing.saas_invoice_line (tenant_id, usage_summary_id)")

    op.execute(
        """
        CREATE TABLE billing.usage_adjustment (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            usage_summary_id uuid NOT NULL,
            reference varchar(120),
            delta_quantity numeric(18,4) NOT NULL DEFAULT 0,
            amount numeric(18,4) NOT NULL,
            reason text NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            applied_invoice_line_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_usage_adjustment_summary FOREIGN KEY (tenant_id, usage_summary_id) REFERENCES billing.usage_summary (tenant_id, id),
            CONSTRAINT fk_usage_adjustment_line FOREIGN KEY (tenant_id, applied_invoice_line_id) REFERENCES billing.saas_invoice_line (tenant_id, id),
            CONSTRAINT uq_usage_adjustment_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_usage_adjustment_nonzero CHECK (delta_quantity <> 0 OR amount <> 0),
            CONSTRAINT ck_usage_adjustment_applied CHECK (status <> 'applied' OR applied_invoice_line_id IS NOT NULL),
            CONSTRAINT ck_usage_adjustment_status CHECK (status IN ('draft', 'applied', 'reversed'))
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_usage_adjustment_reference ON billing.usage_adjustment (tenant_id, reference) WHERE reference IS NOT NULL"
    )
    op.execute("CREATE INDEX ix_usage_adjustment_summary ON billing.usage_adjustment (tenant_id, usage_summary_id)")
    op.execute("CREATE INDEX ix_usage_adjustment_line ON billing.usage_adjustment (tenant_id, applied_invoice_line_id)")

    op.execute(
        """
        CREATE TABLE billing.saas_payment (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            payment_number varchar(60) NOT NULL,
            amount numeric(18,4) NOT NULL,
            method varchar(30) NOT NULL,
            provider varchar(40) NOT NULL,
            provider_reference varchar(160),
            paid_at timestamptz,
            status varchar(20) NOT NULL DEFAULT 'pending',
            failure_reason text,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_saas_payment_number UNIQUE (tenant_id, payment_number),
            CONSTRAINT uq_saas_payment_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_saas_payment_amount CHECK (amount > 0),
            CONSTRAINT ck_saas_payment_settled CHECK (status NOT IN ('succeeded', 'reconciled', 'refunded') OR paid_at IS NOT NULL),
            CONSTRAINT ck_saas_payment_failure CHECK (status <> 'failed' OR failure_reason IS NOT NULL),
            CONSTRAINT ck_saas_payment_status CHECK (status IN ('pending', 'succeeded', 'failed', 'refunded', 'reconciled'))
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_saas_payment_provider_reference ON billing.saas_payment (tenant_id, provider, provider_reference) WHERE provider_reference IS NOT NULL"
    )
    op.execute("CREATE INDEX ix_saas_payment_tenant_status ON billing.saas_payment (tenant_id, status, paid_at)")
    op.execute("CREATE INDEX ix_saas_payment_provider ON billing.saas_payment (tenant_id, provider, provider_reference)")

    op.execute(
        """
        CREATE TABLE billing.saas_payment_allocation (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            payment_id uuid NOT NULL,
            invoice_id uuid NOT NULL,
            amount numeric(18,4) NOT NULL,
            allocated_at timestamptz NOT NULL,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_allocation_payment FOREIGN KEY (tenant_id, payment_id) REFERENCES billing.saas_payment (tenant_id, id),
            CONSTRAINT fk_allocation_invoice FOREIGN KEY (tenant_id, invoice_id) REFERENCES billing.saas_invoice (tenant_id, id),
            CONSTRAINT uq_payment_allocation UNIQUE (tenant_id, payment_id, invoice_id),
            CONSTRAINT uq_saas_payment_allocation_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_saas_payment_allocation_amount CHECK (amount > 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_payment_allocation_payment ON billing.saas_payment_allocation (tenant_id, payment_id)")
    op.execute("CREATE INDEX ix_payment_allocation_invoice ON billing.saas_payment_allocation (tenant_id, invoice_id)")

    tables = [
        "billing_period",
        "usage_rate",
        "usage_record",
        "usage_summary",
        "usage_adjustment",
        "saas_tax_rule",
        "saas_invoice",
        "saas_invoice_line",
        "saas_payment",
        "saas_payment_allocation",
    ]
    for table in tables:
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON billing.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )
        op.execute(f"ALTER TABLE billing.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE billing.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON billing.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )


def downgrade() -> None:
    for table in (
        "saas_payment_allocation",
        "saas_payment",
        "usage_adjustment",
        "saas_invoice_line",
        "saas_invoice",
        "saas_tax_rule",
        "usage_summary",
        "usage_record",
        "usage_rate",
        "billing_period",
    ):
        op.execute(f"DROP TABLE IF EXISTS billing.{table}")
    op.execute("DROP SCHEMA IF EXISTS billing")
