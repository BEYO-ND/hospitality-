"""HR leave, payroll and employee expenses.

Revision ID: 0029_hr_leave_payroll
Revises: 0028_identity_approval
Create Date: 2026-12-17
"""
from alembic import op

revision = "0029_hr_leave_payroll"
down_revision = "0028_identity_approval"
branch_labels = None
depends_on = None

TABLES = [
    "leave_type",
    "leave_balance",
    "leave_request",
    "leave_transaction",
    "payroll_component",
    "employee_compensation",
    "payroll_run",
    "payroll_run_line",
    "payroll_line_detail",
    "expense_category",
    "employee_expense",
    "employee_expense_line",
]


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE hr.leave_type (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            is_paid boolean NOT NULL DEFAULT true,
            requires_approval boolean NOT NULL DEFAULT true,
            accrual_rule varchar(30) NOT NULL DEFAULT 'none',
            default_entitlement_days numeric(8,2) NOT NULL DEFAULT 0,
            carry_over_allowed boolean NOT NULL DEFAULT false,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_leave_type_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_leave_type_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_leave_entitlement CHECK (default_entitlement_days >= 0),
            CONSTRAINT ck_leave_accrual_rule CHECK (accrual_rule IN ('none', 'monthly', 'annual', 'manual')),
            CONSTRAINT ck_leave_type_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_leave_type_code ON hr.leave_type (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE hr.leave_balance (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            employee_id uuid NOT NULL,
            leave_type_id uuid NOT NULL,
            year integer NOT NULL,
            opening_days numeric(8,2) NOT NULL DEFAULT 0,
            accrued_days numeric(8,2) NOT NULL DEFAULT 0,
            used_days numeric(8,2) NOT NULL DEFAULT 0,
            closing_days numeric(8,2) NOT NULL DEFAULT 0,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_balance_employee FOREIGN KEY (tenant_id, employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_balance_type FOREIGN KEY (tenant_id, leave_type_id) REFERENCES hr.leave_type (tenant_id, id),
            CONSTRAINT uq_leave_balance UNIQUE (tenant_id, employee_id, leave_type_id, year),
            CONSTRAINT uq_leave_balance_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_leave_balance_days CHECK (
                opening_days >= 0 AND accrued_days >= 0 AND used_days >= 0 AND closing_days >= 0
                AND closing_days = opening_days + accrued_days - used_days
            )
        )
        """
    )
    op.execute("CREATE INDEX ix_leave_balance_employee ON hr.leave_balance (tenant_id, employee_id, year)")
    op.execute("CREATE INDEX ix_leave_balance_type ON hr.leave_balance (tenant_id, leave_type_id, year)")

    op.execute(
        """
        CREATE TABLE hr.leave_request (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            employee_id uuid NOT NULL,
            leave_type_id uuid NOT NULL,
            request_number varchar(60) NOT NULL,
            start_date date NOT NULL,
            end_date date NOT NULL,
            days_requested numeric(8,2) NOT NULL,
            reason text,
            status varchar(20) NOT NULL DEFAULT 'draft',
            approval_id uuid,
            requested_by uuid NOT NULL REFERENCES identity."user" (id),
            approved_by uuid REFERENCES identity."user" (id),
            approved_at timestamptz,
            rejection_reason text,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_request_employee FOREIGN KEY (tenant_id, employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_request_type FOREIGN KEY (tenant_id, leave_type_id) REFERENCES hr.leave_type (tenant_id, id),
            CONSTRAINT fk_request_approval FOREIGN KEY (tenant_id, approval_id) REFERENCES identity.sensitive_action_approval (tenant_id, id),
            CONSTRAINT uq_leave_request_number UNIQUE (tenant_id, request_number),
            CONSTRAINT uq_leave_request_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_leave_request_dates CHECK (end_date >= start_date AND days_requested > 0),
            CONSTRAINT ck_leave_request_approval CHECK (
                status IN ('approved', 'rejected', 'taken') OR (approved_by IS NULL AND approved_at IS NULL)
            ),
            CONSTRAINT ck_leave_request_reject CHECK (status <> 'rejected' OR rejection_reason IS NOT NULL),
            CONSTRAINT ck_leave_request_status CHECK (status IN ('draft', 'submitted', 'approved', 'rejected', 'taken', 'cancelled'))
        )
        """
    )
    op.execute("CREATE INDEX ix_leave_request_employee ON hr.leave_request (tenant_id, employee_id, start_date)")
    op.execute("CREATE INDEX ix_leave_request_type ON hr.leave_request (tenant_id, leave_type_id, status)")
    op.execute("CREATE INDEX ix_leave_request_approval ON hr.leave_request (tenant_id, approval_id)")

    op.execute(
        """
        CREATE TABLE hr.leave_transaction (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            employee_id uuid NOT NULL,
            leave_type_id uuid NOT NULL,
            leave_request_id uuid,
            leave_balance_id uuid NOT NULL,
            transaction_type varchar(30) NOT NULL,
            days numeric(8,2) NOT NULL,
            transaction_date date NOT NULL,
            year integer NOT NULL,
            reference varchar(120),
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_transaction_employee FOREIGN KEY (tenant_id, employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_transaction_type FOREIGN KEY (tenant_id, leave_type_id) REFERENCES hr.leave_type (tenant_id, id),
            CONSTRAINT fk_transaction_request FOREIGN KEY (tenant_id, leave_request_id) REFERENCES hr.leave_request (tenant_id, id),
            CONSTRAINT fk_transaction_balance FOREIGN KEY (tenant_id, leave_balance_id) REFERENCES hr.leave_balance (tenant_id, id),
            CONSTRAINT ck_leave_transaction_days CHECK (days <> 0),
            CONSTRAINT ck_leave_transaction_type CHECK (transaction_type IN ('accrual', 'usage', 'adjustment', 'carry_over', 'reversal'))
        )
        """
    )
    op.execute("CREATE INDEX ix_leave_transaction_balance ON hr.leave_transaction (tenant_id, leave_balance_id, transaction_date)")
    op.execute("CREATE INDEX ix_leave_transaction_employee ON hr.leave_transaction (tenant_id, employee_id, year)")
    op.execute("CREATE INDEX ix_leave_transaction_request ON hr.leave_transaction (tenant_id, leave_request_id)")

    op.execute(
        """
        CREATE TABLE hr.payroll_component (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            component_type varchar(20) NOT NULL,
            calculation_type varchar(30) NOT NULL,
            is_taxable boolean NOT NULL DEFAULT true,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_payroll_component_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_payroll_component_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_payroll_component_type CHECK (component_type IN ('earning', 'deduction', 'employer')),
            CONSTRAINT ck_payroll_calculation_type CHECK (calculation_type IN ('fixed', 'hourly_rate', 'percentage_of_base')),
            CONSTRAINT ck_payroll_component_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_payroll_component_code ON hr.payroll_component (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE hr.employee_compensation (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            employee_id uuid NOT NULL,
            payroll_component_id uuid NOT NULL,
            amount numeric(18,4),
            percentage numeric(9,6),
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_compensation_employee FOREIGN KEY (tenant_id, employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_compensation_component FOREIGN KEY (tenant_id, payroll_component_id) REFERENCES hr.payroll_component (tenant_id, id),
            CONSTRAINT uq_employee_compensation UNIQUE (tenant_id, employee_id, payroll_component_id, effective_from),
            CONSTRAINT uq_employee_compensation_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_compensation_value CHECK ((amount IS NOT NULL AND percentage IS NULL) OR (amount IS NULL AND percentage IS NOT NULL)),
            CONSTRAINT ck_compensation_amount CHECK (amount IS NULL OR amount >= 0),
            CONSTRAINT ck_compensation_percentage CHECK (percentage IS NULL OR percentage >= 0),
            CONSTRAINT ck_compensation_dates CHECK (effective_to IS NULL OR effective_to >= effective_from)
        )
        """
    )
    op.execute("CREATE INDEX ix_employee_compensation_employee ON hr.employee_compensation (tenant_id, employee_id, effective_from)")
    op.execute("CREATE INDEX ix_employee_compensation_component ON hr.employee_compensation (tenant_id, payroll_component_id)")

    op.execute(
        """
        CREATE TABLE hr.payroll_run (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            legal_entity_id uuid NOT NULL,
            accounting_book_id uuid NOT NULL,
            financial_period_id uuid NOT NULL,
            run_number varchar(60) NOT NULL,
            run_type varchar(20) NOT NULL,
            period_start date NOT NULL,
            period_end date NOT NULL,
            total_gross numeric(18,4) NOT NULL DEFAULT 0,
            total_deductions numeric(18,4) NOT NULL DEFAULT 0,
            total_net numeric(18,4) NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'draft',
            calculated_at timestamptz,
            approval_id uuid,
            approved_by uuid REFERENCES identity."user" (id),
            approved_at timestamptz,
            posted_by uuid REFERENCES identity."user" (id),
            posted_at timestamptz,
            journal_entry_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_payroll_run_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_payroll_run_book FOREIGN KEY (tenant_id, accounting_book_id) REFERENCES finance.accounting_book (tenant_id, id),
            CONSTRAINT fk_payroll_run_period FOREIGN KEY (tenant_id, accounting_book_id, financial_period_id) REFERENCES finance.financial_period (tenant_id, accounting_book_id, id),
            CONSTRAINT fk_payroll_run_approval FOREIGN KEY (tenant_id, approval_id) REFERENCES identity.sensitive_action_approval (tenant_id, id),
            CONSTRAINT fk_payroll_run_journal FOREIGN KEY (tenant_id, journal_entry_id) REFERENCES finance.journal_entry (tenant_id, id),
            CONSTRAINT uq_payroll_run_number UNIQUE (tenant_id, legal_entity_id, run_number),
            CONSTRAINT uq_payroll_run_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_payroll_run_scope_id UNIQUE (tenant_id, accounting_book_id, id),
            CONSTRAINT ck_payroll_run_dates CHECK (period_start <= period_end),
            CONSTRAINT ck_payroll_run_amounts CHECK (total_gross >= 0 AND total_deductions >= 0 AND total_net >= 0 AND total_net = total_gross - total_deductions),
            CONSTRAINT ck_payroll_run_post CHECK (status <> 'posted' OR (journal_entry_id IS NOT NULL AND posted_by IS NOT NULL AND posted_at IS NOT NULL)),
            CONSTRAINT ck_payroll_run_status CHECK (status IN ('draft', 'calculated', 'approved', 'posted', 'cancelled'))
        )
        """
    )
    op.execute("CREATE INDEX ix_payroll_run_entity ON hr.payroll_run (tenant_id, legal_entity_id, period_start)")
    op.execute("CREATE INDEX ix_payroll_run_period ON hr.payroll_run (tenant_id, financial_period_id)")
    op.execute("CREATE INDEX ix_payroll_run_status ON hr.payroll_run (tenant_id, status, period_start)")

    op.execute(
        """
        CREATE TABLE hr.payroll_run_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid,
            payroll_run_id uuid NOT NULL,
            employee_id uuid NOT NULL,
            cost_center_id uuid,
            department_id uuid,
            gross_amount numeric(18,4) NOT NULL DEFAULT 0,
            deductions_amount numeric(18,4) NOT NULL DEFAULT 0,
            net_amount numeric(18,4) NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'calculated',
            journal_line_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_run_line_run FOREIGN KEY (tenant_id, payroll_run_id) REFERENCES hr.payroll_run (tenant_id, id),
            CONSTRAINT fk_run_line_employee FOREIGN KEY (tenant_id, employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_run_line_cost_center FOREIGN KEY (tenant_id, cost_center_id) REFERENCES finance.cost_center (tenant_id, id),
            CONSTRAINT fk_run_line_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_run_line_department FOREIGN KEY (tenant_id, property_id, department_id) REFERENCES property.department (tenant_id, property_id, id),
            CONSTRAINT fk_run_line_journal_line FOREIGN KEY (tenant_id, journal_line_id) REFERENCES finance.journal_line (tenant_id, id),
            CONSTRAINT uq_payroll_run_line UNIQUE (tenant_id, payroll_run_id, employee_id),
            CONSTRAINT uq_payroll_run_line_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_payroll_line_amounts CHECK (
                gross_amount >= 0 AND deductions_amount >= 0 AND net_amount >= 0 AND net_amount = gross_amount - deductions_amount
            ),
            CONSTRAINT ck_payroll_line_post CHECK (status <> 'posted' OR journal_line_id IS NOT NULL),
            CONSTRAINT ck_payroll_line_status CHECK (status IN ('calculated', 'approved', 'posted'))
        )
        """
    )
    op.execute("CREATE INDEX ix_payroll_line_run ON hr.payroll_run_line (tenant_id, payroll_run_id)")
    op.execute("CREATE INDEX ix_payroll_line_employee ON hr.payroll_run_line (tenant_id, employee_id, created_at)")
    op.execute("CREATE INDEX ix_payroll_line_cost_center ON hr.payroll_run_line (tenant_id, cost_center_id)")

    op.execute(
        """
        CREATE TABLE hr.payroll_line_detail (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            payroll_run_line_id uuid NOT NULL,
            payroll_component_id uuid NOT NULL,
            quantity numeric(12,4),
            rate numeric(18,4),
            amount numeric(18,4) NOT NULL,
            is_taxable_snapshot boolean NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_detail_line FOREIGN KEY (tenant_id, payroll_run_line_id) REFERENCES hr.payroll_run_line (tenant_id, id),
            CONSTRAINT fk_detail_component FOREIGN KEY (tenant_id, payroll_component_id) REFERENCES hr.payroll_component (tenant_id, id),
            CONSTRAINT uq_payroll_line_detail UNIQUE (tenant_id, payroll_run_line_id, payroll_component_id),
            CONSTRAINT ck_payroll_detail_amount CHECK (amount >= 0 AND (quantity IS NULL OR quantity >= 0) AND (rate IS NULL OR rate >= 0))
        )
        """
    )
    op.execute("CREATE INDEX ix_payroll_detail_line ON hr.payroll_line_detail (tenant_id, payroll_run_line_id)")
    op.execute("CREATE INDEX ix_payroll_detail_component ON hr.payroll_line_detail (tenant_id, payroll_component_id)")

    op.execute(
        """
        CREATE TABLE hr.expense_category (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            requires_receipt boolean NOT NULL DEFAULT true,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_expense_category_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_expense_category_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_expense_category_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_expense_category_code ON hr.expense_category (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE hr.employee_expense (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            employee_id uuid NOT NULL,
            expense_number varchar(60) NOT NULL,
            submitted_at timestamptz,
            total_amount numeric(18,4) NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'draft',
            approval_id uuid,
            approved_by uuid REFERENCES identity."user" (id),
            approved_at timestamptz,
            payment_id uuid,
            journal_entry_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_expense_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_expense_employee FOREIGN KEY (tenant_id, employee_id) REFERENCES hr.employee (tenant_id, id),
            CONSTRAINT fk_expense_approval FOREIGN KEY (tenant_id, approval_id) REFERENCES identity.sensitive_action_approval (tenant_id, id),
            CONSTRAINT fk_expense_payment FOREIGN KEY (tenant_id, payment_id) REFERENCES finance.payment (tenant_id, id),
            CONSTRAINT fk_expense_journal FOREIGN KEY (tenant_id, journal_entry_id) REFERENCES finance.journal_entry (tenant_id, id),
            CONSTRAINT uq_employee_expense_number UNIQUE (tenant_id, expense_number),
            CONSTRAINT uq_expense_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_expense_scope_id UNIQUE (tenant_id, property_id, id),
            CONSTRAINT ck_expense_amount CHECK (total_amount >= 0),
            CONSTRAINT ck_expense_submit CHECK (status = 'draft' OR submitted_at IS NOT NULL),
            CONSTRAINT ck_expense_approve CHECK (status IN ('approved', 'reimbursed') OR (approved_by IS NULL AND approved_at IS NULL)),
            CONSTRAINT ck_expense_reimburse CHECK (status <> 'reimbursed' OR (payment_id IS NOT NULL AND journal_entry_id IS NOT NULL)),
            CONSTRAINT ck_expense_status CHECK (status IN ('draft', 'submitted', 'approved', 'rejected', 'reimbursed', 'cancelled'))
        )
        """
    )
    op.execute("CREATE INDEX ix_expense_employee ON hr.employee_expense (tenant_id, employee_id, created_at)")
    op.execute("CREATE INDEX ix_expense_property ON hr.employee_expense (tenant_id, property_id, status)")
    op.execute("CREATE INDEX ix_expense_payment ON hr.employee_expense (tenant_id, payment_id)")

    op.execute(
        """
        CREATE TABLE hr.employee_expense_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            expense_id uuid NOT NULL,
            line_no integer NOT NULL,
            expense_category_id uuid NOT NULL,
            expense_date date NOT NULL,
            description varchar(255) NOT NULL,
            amount numeric(18,4) NOT NULL,
            tax_code_id uuid,
            tax_rate numeric(12,6),
            tax_amount numeric(18,4) NOT NULL DEFAULT 0,
            receipt_reference varchar(200),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_expense_line_expense FOREIGN KEY (tenant_id, property_id, expense_id) REFERENCES hr.employee_expense (tenant_id, property_id, id),
            CONSTRAINT fk_expense_line_category FOREIGN KEY (tenant_id, expense_category_id) REFERENCES hr.expense_category (tenant_id, id),
            CONSTRAINT fk_expense_line_tax FOREIGN KEY (tenant_id, tax_code_id) REFERENCES finance.tax_code (tenant_id, id),
            CONSTRAINT uq_expense_line UNIQUE (tenant_id, expense_id, line_no),
            CONSTRAINT ck_expense_line_amount CHECK (amount >= 0 AND tax_amount >= 0),
            CONSTRAINT ck_expense_line_tax CHECK (tax_code_id IS NULL OR tax_rate IS NOT NULL)
        )
        """
    )
    op.execute("CREATE INDEX ix_expense_line_expense ON hr.employee_expense_line (tenant_id, expense_id, line_no)")
    op.execute("CREATE INDEX ix_expense_line_category ON hr.employee_expense_line (tenant_id, expense_category_id)")
    op.execute("CREATE INDEX ix_expense_line_tax_code ON hr.employee_expense_line (tenant_id, tax_code_id)")

    for table in TABLES:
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
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE IF EXISTS hr.{table}")
