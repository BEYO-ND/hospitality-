"""Finance tail: budgets, assets, consolidation and eliminations.

Revision ID: 0026_finance_tail
Revises: 0025_finance_ap_ar
Create Date: 2026-12-17
"""
from alembic import op

revision = "0026_finance_tail"
down_revision = "0025_finance_ap_ar"
branch_labels = None
depends_on = None

ZERO = "'00000000-0000-0000-0000-000000000000'::uuid"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE finance.budget (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            accounting_book_id uuid NOT NULL,
            financial_period_id uuid NOT NULL,
            cost_center_id uuid,
            account_id uuid,
            amount numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_budget_book FOREIGN KEY (tenant_id, accounting_book_id) REFERENCES finance.accounting_book (tenant_id, id),
            CONSTRAINT fk_budget_period FOREIGN KEY (tenant_id, financial_period_id) REFERENCES finance.financial_period (tenant_id, id),
            CONSTRAINT fk_budget_cost_center FOREIGN KEY (tenant_id, cost_center_id) REFERENCES finance.cost_center (tenant_id, id),
            CONSTRAINT fk_budget_account FOREIGN KEY (tenant_id, account_id) REFERENCES finance.account (tenant_id, id),
            CONSTRAINT ck_budget_amount CHECK (amount >= 0),
            CONSTRAINT ck_budget_status CHECK (status IN ('draft', 'approved', 'closed'))
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_budget ON finance.budget (tenant_id, accounting_book_id, financial_period_id, COALESCE(cost_center_id, {ZERO}), COALESCE(account_id, {ZERO}))"
    )
    op.execute("CREATE INDEX ix_budget_book ON finance.budget (tenant_id, accounting_book_id)")
    op.execute("CREATE INDEX ix_budget_period ON finance.budget (tenant_id, financial_period_id)")

    op.execute(
        """
        CREATE TABLE finance.asset_category (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            useful_life_months integer NOT NULL,
            depreciation_method varchar(30) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_asset_category_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_asset_category_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_asset_category_life CHECK (useful_life_months >= 0),
            CONSTRAINT ck_asset_category_method CHECK (depreciation_method IN ('straight_line', 'none')),
            CONSTRAINT ck_asset_category_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_asset_category_code ON finance.asset_category (tenant_id, code)")

    op.execute(
        """
        CREATE TABLE finance.asset (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            asset_number varchar(60) NOT NULL,
            category_id uuid NOT NULL,
            property_id uuid,
            legal_entity_id uuid NOT NULL,
            accounting_book_id uuid NOT NULL,
            acquisition_date date NOT NULL,
            acquisition_cost numeric(18,4) NOT NULL,
            accumulated_depreciation numeric(18,4) NOT NULL DEFAULT 0,
            status varchar(20) NOT NULL DEFAULT 'in_service',
            journal_entry_id uuid,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_asset_category FOREIGN KEY (tenant_id, category_id) REFERENCES finance.asset_category (tenant_id, id),
            CONSTRAINT fk_asset_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_asset_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_asset_book FOREIGN KEY (tenant_id, accounting_book_id) REFERENCES finance.accounting_book (tenant_id, id),
            CONSTRAINT fk_asset_journal FOREIGN KEY (tenant_id, journal_entry_id) REFERENCES finance.journal_entry (tenant_id, id),
            CONSTRAINT uq_asset_number UNIQUE (tenant_id, asset_number),
            CONSTRAINT uq_asset_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_asset_costs CHECK (acquisition_cost >= 0 AND accumulated_depreciation >= 0 AND accumulated_depreciation <= acquisition_cost),
            CONSTRAINT ck_asset_status CHECK (status IN ('in_service', 'disposed', 'written_off'))
        )
        """
    )
    op.execute("CREATE INDEX ix_asset_category ON finance.asset (tenant_id, category_id)")
    op.execute("CREATE INDEX ix_asset_property ON finance.asset (tenant_id, property_id)")
    op.execute("CREATE INDEX ix_asset_book ON finance.asset (tenant_id, accounting_book_id)")

    op.execute(
        """
        CREATE TABLE finance.asset_depreciation (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            asset_id uuid NOT NULL,
            financial_period_id uuid NOT NULL,
            amount numeric(18,4) NOT NULL,
            accumulated_amount numeric(18,4) NOT NULL,
            journal_entry_id uuid,
            status varchar(20) NOT NULL DEFAULT 'planned',
            posted_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_depreciation_asset FOREIGN KEY (tenant_id, asset_id) REFERENCES finance.asset (tenant_id, id),
            CONSTRAINT fk_depreciation_period FOREIGN KEY (tenant_id, financial_period_id) REFERENCES finance.financial_period (tenant_id, id),
            CONSTRAINT fk_depreciation_journal FOREIGN KEY (tenant_id, journal_entry_id) REFERENCES finance.journal_entry (tenant_id, id),
            CONSTRAINT uq_asset_depreciation UNIQUE (tenant_id, asset_id, financial_period_id),
            CONSTRAINT uq_asset_depreciation_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_depreciation_amount CHECK (amount > 0 AND accumulated_amount >= amount),
            CONSTRAINT ck_depreciation_post CHECK (status <> 'posted' OR (journal_entry_id IS NOT NULL AND posted_at IS NOT NULL)),
            CONSTRAINT ck_depreciation_status CHECK (status IN ('planned', 'posted', 'reversed'))
        )
        """
    )
    op.execute("CREATE INDEX ix_depreciation_asset ON finance.asset_depreciation (tenant_id, asset_id, financial_period_id)")
    op.execute("CREATE INDEX ix_depreciation_period ON finance.asset_depreciation (tenant_id, financial_period_id)")

    op.execute(
        """
        CREATE TABLE finance.consolidation_group (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            organization_id uuid NOT NULL,
            code varchar(40) NOT NULL,
            name varchar(160) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_consolidation_group_org FOREIGN KEY (tenant_id, organization_id) REFERENCES organization.organization (tenant_id, id),
            CONSTRAINT uq_consolidation_group_code UNIQUE (tenant_id, code),
            CONSTRAINT uq_consolidation_group_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_consolidation_group_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_consolidation_group_org ON finance.consolidation_group (tenant_id, organization_id)")

    op.execute(
        """
        CREATE TABLE finance.consolidation_group_member (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            consolidation_group_id uuid NOT NULL,
            legal_entity_id uuid NOT NULL,
            effective_from date NOT NULL,
            effective_to date,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_group_member_group FOREIGN KEY (tenant_id, consolidation_group_id) REFERENCES finance.consolidation_group (tenant_id, id),
            CONSTRAINT fk_group_member_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT uq_group_member UNIQUE (tenant_id, consolidation_group_id, legal_entity_id, effective_from),
            CONSTRAINT ck_group_member_dates CHECK (effective_to IS NULL OR effective_to >= effective_from)
        )
        """
    )
    op.execute("CREATE INDEX ix_group_member_group ON finance.consolidation_group_member (tenant_id, consolidation_group_id)")
    op.execute("CREATE INDEX ix_group_member_entity ON finance.consolidation_group_member (tenant_id, legal_entity_id)")

    op.execute(
        """
        CREATE TABLE finance.intercompany_transaction (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            from_legal_entity_id uuid NOT NULL,
            to_legal_entity_id uuid NOT NULL,
            property_id uuid,
            transaction_date date NOT NULL,
            amount numeric(18,4) NOT NULL,
            description text,
            status varchar(20) NOT NULL DEFAULT 'draft',
            journal_entry_id uuid,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_intercompany_from FOREIGN KEY (tenant_id, from_legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_intercompany_to FOREIGN KEY (tenant_id, to_legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_intercompany_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_intercompany_journal FOREIGN KEY (tenant_id, journal_entry_id) REFERENCES finance.journal_entry (tenant_id, id),
            CONSTRAINT uq_intercompany_transaction_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_intercompany_entities CHECK (from_legal_entity_id <> to_legal_entity_id),
            CONSTRAINT ck_intercompany_amount CHECK (amount > 0),
            CONSTRAINT ck_intercompany_status CHECK (status IN ('draft', 'posted', 'eliminated'))
        )
        """
    )
    op.execute("CREATE INDEX ix_intercompany_from ON finance.intercompany_transaction (tenant_id, from_legal_entity_id, transaction_date)")
    op.execute("CREATE INDEX ix_intercompany_to ON finance.intercompany_transaction (tenant_id, to_legal_entity_id, transaction_date)")

    op.execute(
        """
        CREATE TABLE finance.elimination_entry (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            consolidation_group_id uuid NOT NULL,
            financial_period_id uuid NOT NULL,
            intercompany_transaction_id uuid,
            journal_entry_id uuid,
            amount numeric(18,4) NOT NULL,
            description text,
            status varchar(20) NOT NULL DEFAULT 'draft',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_elimination_group FOREIGN KEY (tenant_id, consolidation_group_id) REFERENCES finance.consolidation_group (tenant_id, id),
            CONSTRAINT fk_elimination_period FOREIGN KEY (tenant_id, financial_period_id) REFERENCES finance.financial_period (tenant_id, id),
            CONSTRAINT fk_elimination_intercompany FOREIGN KEY (tenant_id, intercompany_transaction_id) REFERENCES finance.intercompany_transaction (tenant_id, id),
            CONSTRAINT fk_elimination_journal FOREIGN KEY (tenant_id, journal_entry_id) REFERENCES finance.journal_entry (tenant_id, id),
            CONSTRAINT ck_elimination_amount CHECK (amount > 0),
            CONSTRAINT ck_elimination_status CHECK (status IN ('draft', 'posted', 'reversed'))
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_elimination_entry ON finance.elimination_entry (tenant_id, consolidation_group_id, financial_period_id, COALESCE(intercompany_transaction_id, {ZERO}))"
    )
    op.execute("CREATE INDEX ix_elimination_group ON finance.elimination_entry (tenant_id, consolidation_group_id, financial_period_id)")
    op.execute("CREATE INDEX ix_elimination_intercompany ON finance.elimination_entry (tenant_id, intercompany_transaction_id)")

    for table in (
        "budget",
        "asset_category",
        "asset",
        "asset_depreciation",
        "consolidation_group",
        "consolidation_group_member",
        "intercompany_transaction",
        "elimination_entry",
    ):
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

    # Remaining deferred Finance references.
    deferred = [
        ("procurement.supplier_invoice_line", "finance.account", "fk_invoice_line_expense_account", "(tenant_id, expense_account_id)", "(tenant_id, id)"),
        ("laundry.linen_exception", "finance.journal_line", "fk_exception_journal_line", "(tenant_id, finance_journal_line_id)", "(tenant_id, id)"),
    ]
    for source, target, name, columns, target_columns in deferred:
        op.execute(f"ALTER TABLE {source} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {target} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {source} ADD CONSTRAINT {name} FOREIGN KEY {columns} REFERENCES {target} {target_columns}")
        op.execute(f"ALTER TABLE {source} FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {target} FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.execute("ALTER TABLE laundry.linen_exception DROP CONSTRAINT IF EXISTS fk_exception_journal_line")
    op.execute("ALTER TABLE procurement.supplier_invoice_line DROP CONSTRAINT IF EXISTS fk_invoice_line_expense_account")
    for table in (
        "elimination_entry",
        "intercompany_transaction",
        "consolidation_group_member",
        "consolidation_group",
        "asset_depreciation",
        "asset",
        "asset_category",
        "budget",
    ):
        op.execute(f"DROP TABLE IF EXISTS finance.{table}")
