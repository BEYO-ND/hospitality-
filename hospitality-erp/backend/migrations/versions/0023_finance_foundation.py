"""Finance foundation: books, periods, accounts, cost centres, tax.

Revision ID: 0023_finance_foundation
Revises: 0022_laundry_jobs
Create Date: 2026-12-17
"""
from alembic import op

revision = "0023_finance_foundation"
down_revision = "0022_laundry_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS finance")

    op.execute(
        """
        CREATE TABLE finance.accounting_book (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            legal_entity_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            book_type varchar(30) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_accounting_book_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT uq_accounting_book_code UNIQUE (tenant_id, legal_entity_id, code),
            CONSTRAINT uq_accounting_book_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_accounting_book_type CHECK (book_type IN ('operational', 'consolidation', 'intercompany')),
            CONSTRAINT ck_accounting_book_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_accounting_book_entity ON finance.accounting_book (tenant_id, legal_entity_id)")
    op.execute("CREATE INDEX ix_accounting_book_code ON finance.accounting_book (tenant_id, legal_entity_id, code)")

    op.execute(
        """
        CREATE TABLE finance.financial_period (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            accounting_book_id uuid NOT NULL,
            year integer NOT NULL,
            month integer NOT NULL,
            start_date date NOT NULL,
            end_date date NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'open',
            closed_at timestamptz,
            closed_by uuid REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_financial_period_book FOREIGN KEY (tenant_id, accounting_book_id) REFERENCES finance.accounting_book (tenant_id, id),
            CONSTRAINT uq_financial_period UNIQUE (tenant_id, accounting_book_id, year, month),
            CONSTRAINT uq_financial_period_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_financial_period_scope_id UNIQUE (tenant_id, accounting_book_id, id),
            CONSTRAINT ck_financial_period_month CHECK (month BETWEEN 1 AND 12),
            CONSTRAINT ck_financial_period_dates CHECK (start_date <= end_date AND EXTRACT(YEAR FROM start_date) = year AND EXTRACT(MONTH FROM start_date) = month),
            CONSTRAINT ck_period_close CHECK (status = 'open' OR (closed_at IS NOT NULL AND closed_by IS NOT NULL)),
            CONSTRAINT ck_financial_period_status CHECK (status IN ('open', 'closed', 'locked'))
        )
        """
    )
    op.execute("CREATE INDEX ix_financial_period_book ON finance.financial_period (tenant_id, accounting_book_id, year, month)")
    op.execute("CREATE INDEX ix_financial_period_status ON finance.financial_period (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE finance.account (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            parent_account_id uuid,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            account_type varchar(30) NOT NULL,
            is_control boolean NOT NULL DEFAULT false,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_account_parent FOREIGN KEY (tenant_id, parent_account_id) REFERENCES finance.account (tenant_id, id),
            CONSTRAINT uq_account_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_account_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_account_no_self_parent CHECK (parent_account_id <> id),
            CONSTRAINT ck_account_type CHECK (account_type IN ('asset', 'liability', 'equity', 'revenue', 'expense')),
            CONSTRAINT ck_account_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_account_parent ON finance.account (tenant_id, parent_account_id)")
    op.execute("CREATE INDEX ix_account_code ON finance.account (tenant_id, code)")
    op.execute("CREATE INDEX ix_account_type ON finance.account (tenant_id, account_type)")

    op.execute(
        """
        CREATE TABLE finance.cost_center (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid,
            department_id uuid,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_cost_center_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_cost_center_department FOREIGN KEY (tenant_id, property_id, department_id) REFERENCES property.department (tenant_id, property_id, id),
            CONSTRAINT uq_cost_center_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_cost_center_tenant_id UNIQUE (tenant_id, id)
        )
        """
    )
    op.execute("CREATE INDEX ix_cost_center_property ON finance.cost_center (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_cost_center_code ON finance.cost_center (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE finance.deposit_policy (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            recognition_rule varchar(40) NOT NULL,
            is_liability boolean NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_deposit_policy_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_deposit_policy_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_deposit_policy_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_deposit_policy_code ON finance.deposit_policy (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE finance.tax_code (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            description text,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_tax_code_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_tax_code_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_tax_code_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_tax_code_code ON finance.tax_code (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE finance.tax_rule (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            tax_code_id uuid NOT NULL,
            rate numeric(12,6) NOT NULL,
            calculation_order integer NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_tax_rule_code FOREIGN KEY (tenant_id, tax_code_id) REFERENCES finance.tax_code (tenant_id, id),
            CONSTRAINT uq_tax_rule UNIQUE (tenant_id, tax_code_id, effective_from, calculation_order),
            CONSTRAINT uq_tax_rule_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_tax_rule_rate CHECK (rate >= 0),
            CONSTRAINT ck_tax_rule_dates CHECK (effective_to IS NULL OR effective_to >= effective_from),
            CONSTRAINT ck_tax_rule_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_tax_rule_code ON finance.tax_rule (tenant_id, tax_code_id, effective_from)")
    op.execute("CREATE INDEX ix_tax_rule_effective ON finance.tax_rule (tenant_id, effective_from, effective_to)")

    op.execute(
        """
        CREATE TABLE finance.tax_component (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            tax_rule_id uuid NOT NULL,
            component_tax_code_id uuid NOT NULL,
            calculation_order integer NOT NULL,
            base_includes_prior_components boolean NOT NULL DEFAULT false,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_tax_component_rule FOREIGN KEY (tenant_id, tax_rule_id) REFERENCES finance.tax_rule (tenant_id, id),
            CONSTRAINT fk_tax_component_code FOREIGN KEY (tenant_id, component_tax_code_id) REFERENCES finance.tax_code (tenant_id, id),
            CONSTRAINT uq_tax_component UNIQUE (tenant_id, tax_rule_id, calculation_order),
            CONSTRAINT ck_tax_component_order CHECK (calculation_order > 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_tax_component_rule ON finance.tax_component (tenant_id, tax_rule_id, calculation_order)")
    op.execute("CREATE INDEX ix_tax_component_code ON finance.tax_component (tenant_id, component_tax_code_id)")

    for table in ("accounting_book", "financial_period", "account", "cost_center", "deposit_policy", "tax_code", "tax_rule", "tax_component"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_updated_at
            BEFORE UPDATE ON finance.{table}
            FOR EACH ROW EXECUTE FUNCTION public.set_updated_at()
            """
        )
        op.execute(f"ALTER TABLE finance.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE finance.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON finance.{table}
              USING (tenant_id = current_setting('app.tenant_id')::uuid)
              WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
            """
        )

    # Resolve deferred tax_code and accounting_book references now that finance exists.
    deferred = [
        ("pms.reservation", "finance.tax_code", "fk_reservation_tax_code", "(tenant_id, tax_code_id)", "(tenant_id, id)"),
        ("pms.reservation_nightly_rate", "finance.tax_code", "fk_nightly_rate_tax_code", "(tenant_id, tax_code_id)", "(tenant_id, id)"),
        ("guests.folio", "finance.accounting_book", "fk_folio_book", "(tenant_id, accounting_book_id)", "(tenant_id, id)"),
        ("guests.folio_line", "finance.tax_code", "fk_folio_line_tax_code", "(tenant_id, tax_code_id)", "(tenant_id, id)"),
        ("guests.folio_line_tax", "finance.tax_code", "fk_line_tax_code", "(tenant_id, tax_code_id)", "(tenant_id, id)"),
        ("restaurant.menu_item", "finance.tax_code", "fk_menu_item_tax_code", "(tenant_id, tax_code_id)", "(tenant_id, id)"),
        ("restaurant.order_line_tax", "finance.tax_code", "fk_order_line_tax_code", "(tenant_id, tax_code_id)", "(tenant_id, id)"),
        ("restaurant.meal_package", "finance.tax_code", "fk_meal_package_tax_code", "(tenant_id, tax_code_id)", "(tenant_id, id)"),
        ("restaurant.meal_package_revision", "finance.tax_code", "fk_package_revision_tax_code", "(tenant_id, tax_code_id)", "(tenant_id, id)"),
        ("procurement.purchase_request_line", "finance.tax_code", "fk_request_line_tax_code", "(tenant_id, tax_code_id)", "(tenant_id, id)"),
        ("procurement.purchase_order_line", "finance.tax_code", "fk_po_line_tax_code", "(tenant_id, tax_code_id)", "(tenant_id, id)"),
        ("procurement.supplier_invoice_line", "finance.tax_code", "fk_invoice_line_tax_code", "(tenant_id, tax_code_id)", "(tenant_id, id)"),
    ]
    for source, target, name, columns, target_columns in deferred:
        op.execute(f"ALTER TABLE {source} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {target} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {source} ADD CONSTRAINT {name} FOREIGN KEY {columns} REFERENCES {target} {target_columns}")
        op.execute(f"ALTER TABLE {source} FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {target} FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    for name, table in (
        ("fk_invoice_line_tax_code", "procurement.supplier_invoice_line"),
        ("fk_po_line_tax_code", "procurement.purchase_order_line"),
        ("fk_request_line_tax_code", "procurement.purchase_request_line"),
        ("fk_package_revision_tax_code", "restaurant.meal_package_revision"),
        ("fk_meal_package_tax_code", "restaurant.meal_package"),
        ("fk_order_line_tax_code", "restaurant.order_line_tax"),
        ("fk_menu_item_tax_code", "restaurant.menu_item"),
        ("fk_line_tax_code", "guests.folio_line_tax"),
        ("fk_folio_line_tax_code", "guests.folio_line"),
        ("fk_folio_book", "guests.folio"),
        ("fk_nightly_rate_tax_code", "pms.reservation_nightly_rate"),
        ("fk_reservation_tax_code", "pms.reservation"),
    ):
        op.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {name}")
    for table in ("tax_component", "tax_rule", "tax_code", "deposit_policy", "cost_center", "account", "financial_period", "accounting_book"):
        op.execute(f"DROP TABLE IF EXISTS finance.{table}")
    op.execute("DROP SCHEMA IF EXISTS finance")
