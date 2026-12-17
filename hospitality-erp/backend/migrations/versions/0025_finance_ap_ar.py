"""Finance: AP/AR invoices, bank accounts, payments, allocations and reconciliation.

Revision ID: 0025_finance_ap_ar
Revises: 0024_finance_journals
Create Date: 2026-12-17
"""
from alembic import op

revision = "0025_finance_ap_ar"
down_revision = "0024_finance_journals"
branch_labels = None
depends_on = None

ZERO = "'00000000-0000-0000-0000-000000000000'::uuid"


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE finance.ap_invoice (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            legal_entity_id uuid NOT NULL,
            accounting_book_id uuid NOT NULL,
            supplier_id uuid NOT NULL,
            invoice_number varchar(80) NOT NULL,
            invoice_date date NOT NULL,
            due_date date,
            total_amount numeric(18,4) NOT NULL,
            balance_amount numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'open',
            journal_entry_id uuid,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_ap_invoice_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_ap_invoice_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_ap_invoice_book FOREIGN KEY (tenant_id, accounting_book_id) REFERENCES finance.accounting_book (tenant_id, id),
            CONSTRAINT fk_ap_invoice_supplier FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id),
            CONSTRAINT fk_ap_invoice_journal FOREIGN KEY (tenant_id, journal_entry_id) REFERENCES finance.journal_entry (tenant_id, id),
            CONSTRAINT uq_ap_invoice_number UNIQUE (tenant_id, supplier_id, invoice_number),
            CONSTRAINT uq_ap_invoice_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_ap_invoice_dates CHECK (due_date IS NULL OR due_date >= invoice_date),
            CONSTRAINT ck_ap_invoice_amounts CHECK (total_amount >= 0 AND balance_amount >= 0 AND balance_amount <= total_amount),
            CONSTRAINT ck_ap_invoice_status CHECK (status IN ('open', 'partially_paid', 'paid', 'void'))
        )
        """
    )
    op.execute("CREATE INDEX ix_ap_invoice_supplier ON finance.ap_invoice (tenant_id, supplier_id)")
    op.execute("CREATE INDEX ix_ap_invoice_book ON finance.ap_invoice (tenant_id, accounting_book_id, invoice_date)")
    op.execute("CREATE INDEX ix_ap_invoice_status ON finance.ap_invoice (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE finance.ar_invoice (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            property_id uuid NOT NULL,
            legal_entity_id uuid NOT NULL,
            accounting_book_id uuid NOT NULL,
            folio_id uuid,
            customer_type varchar(30) NOT NULL,
            invoice_number varchar(80) NOT NULL,
            invoice_date date NOT NULL,
            due_date date,
            total_amount numeric(18,4) NOT NULL,
            balance_amount numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'open',
            journal_entry_id uuid,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_ar_invoice_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_ar_invoice_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_ar_invoice_book FOREIGN KEY (tenant_id, accounting_book_id) REFERENCES finance.accounting_book (tenant_id, id),
            CONSTRAINT fk_ar_invoice_folio FOREIGN KEY (tenant_id, folio_id) REFERENCES guests.folio (tenant_id, id),
            CONSTRAINT fk_ar_invoice_journal FOREIGN KEY (tenant_id, journal_entry_id) REFERENCES finance.journal_entry (tenant_id, id),
            CONSTRAINT uq_ar_invoice_number UNIQUE (tenant_id, property_id, invoice_number),
            CONSTRAINT uq_ar_invoice_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_ar_invoice_dates CHECK (due_date IS NULL OR due_date >= invoice_date),
            CONSTRAINT ck_ar_invoice_amounts CHECK (total_amount >= 0 AND balance_amount >= 0 AND balance_amount <= total_amount),
            CONSTRAINT ck_ar_invoice_status CHECK (status IN ('open', 'partially_paid', 'paid', 'void'))
        )
        """
    )
    op.execute("CREATE INDEX ix_ar_invoice_property ON finance.ar_invoice (tenant_id, property_id, invoice_date)")
    op.execute("CREATE INDEX ix_ar_invoice_folio ON finance.ar_invoice (tenant_id, folio_id)")
    op.execute("CREATE INDEX ix_ar_invoice_status ON finance.ar_invoice (tenant_id, status)")

    op.execute(
        """
        CREATE TABLE finance.bank_account (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            legal_entity_id uuid NOT NULL,
            bank_name varchar(160) NOT NULL,
            account_number_masked varchar(40) NOT NULL,
            account_type varchar(30) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'active',
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_bank_account_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT uq_bank_account_number UNIQUE (tenant_id, legal_entity_id, account_number_masked),
            CONSTRAINT uq_bank_account_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_bank_account_status CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_bank_account_entity ON finance.bank_account (tenant_id, legal_entity_id)")

    op.execute(
        """
        CREATE TABLE finance.payment (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            payment_type varchar(20) NOT NULL,
            direction varchar(20) NOT NULL,
            legal_entity_id uuid NOT NULL,
            bank_account_id uuid,
            supplier_id uuid,
            folio_payment_id uuid,
            accounting_book_id uuid,
            amount numeric(18,4) NOT NULL,
            paid_at timestamptz NOT NULL,
            reference varchar(120),
            status varchar(20) NOT NULL DEFAULT 'draft',
            journal_entry_id uuid,
            source_module varchar(40) NOT NULL,
            source_id uuid,
            idempotency_key varchar(120) NOT NULL,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_payment_entity FOREIGN KEY (tenant_id, legal_entity_id) REFERENCES organization.legal_entity (tenant_id, id),
            CONSTRAINT fk_payment_bank FOREIGN KEY (tenant_id, bank_account_id) REFERENCES finance.bank_account (tenant_id, id),
            CONSTRAINT fk_payment_supplier FOREIGN KEY (tenant_id, supplier_id) REFERENCES procurement.supplier (tenant_id, id),
            CONSTRAINT fk_payment_folio FOREIGN KEY (tenant_id, folio_payment_id) REFERENCES guests.folio_payment (tenant_id, id),
            CONSTRAINT fk_payment_book FOREIGN KEY (tenant_id, accounting_book_id) REFERENCES finance.accounting_book (tenant_id, id),
            CONSTRAINT fk_payment_journal FOREIGN KEY (tenant_id, journal_entry_id) REFERENCES finance.journal_entry (tenant_id, id),
            CONSTRAINT uq_payment_idempotency UNIQUE (tenant_id, source_module, idempotency_key),
            CONSTRAINT uq_payment_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_payment_amount CHECK (amount > 0),
            CONSTRAINT ck_payment_direction CHECK (
                (payment_type IN ('ap', 'refund') AND direction = 'outbound')
                OR (payment_type IN ('ar', 'deposit') AND direction = 'inbound')
            ),
            CONSTRAINT ck_payment_post CHECK (status <> 'posted' OR journal_entry_id IS NOT NULL),
            CONSTRAINT ck_payment_status CHECK (status IN ('draft', 'approved', 'posted', 'void'))
        )
        """
    )
    op.execute("CREATE INDEX ix_payment_entity ON finance.payment (tenant_id, legal_entity_id, paid_at)")
    op.execute("CREATE INDEX ix_payment_supplier ON finance.payment (tenant_id, supplier_id)")
    op.execute("CREATE INDEX ix_payment_source ON finance.payment (tenant_id, source_module, source_id)")

    op.execute(
        """
        CREATE TABLE finance.payment_allocation (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            payment_id uuid NOT NULL,
            ap_invoice_id uuid,
            ar_invoice_id uuid,
            amount numeric(18,4) NOT NULL,
            allocated_at timestamptz NOT NULL,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_payment_allocation_payment FOREIGN KEY (tenant_id, payment_id) REFERENCES finance.payment (tenant_id, id),
            CONSTRAINT fk_payment_allocation_ap FOREIGN KEY (tenant_id, ap_invoice_id) REFERENCES finance.ap_invoice (tenant_id, id),
            CONSTRAINT fk_payment_allocation_ar FOREIGN KEY (tenant_id, ar_invoice_id) REFERENCES finance.ar_invoice (tenant_id, id),
            CONSTRAINT ck_allocation_target CHECK (
                (ap_invoice_id IS NOT NULL AND ar_invoice_id IS NULL)
                OR (ap_invoice_id IS NULL AND ar_invoice_id IS NOT NULL)
            ),
            CONSTRAINT ck_allocation_amount CHECK (amount > 0)
        )
        """
    )
    op.execute(
        f"CREATE UNIQUE INDEX uq_payment_allocation ON finance.payment_allocation (tenant_id, payment_id, COALESCE(ap_invoice_id, {ZERO}), COALESCE(ar_invoice_id, {ZERO}))"
    )
    op.execute("CREATE INDEX ix_allocation_payment ON finance.payment_allocation (tenant_id, payment_id)")
    op.execute("CREATE INDEX ix_allocation_ap ON finance.payment_allocation (tenant_id, ap_invoice_id)")
    op.execute("CREATE INDEX ix_allocation_ar ON finance.payment_allocation (tenant_id, ar_invoice_id)")

    op.execute(
        """
        CREATE TABLE finance.bank_reconciliation (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            bank_account_id uuid NOT NULL,
            financial_period_id uuid NOT NULL,
            statement_date date NOT NULL,
            statement_balance numeric(18,4) NOT NULL,
            book_balance numeric(18,4) NOT NULL,
            difference_amount numeric(18,4) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            notes text,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_reconciliation_account FOREIGN KEY (tenant_id, bank_account_id) REFERENCES finance.bank_account (tenant_id, id),
            CONSTRAINT fk_reconciliation_period FOREIGN KEY (tenant_id, financial_period_id) REFERENCES finance.financial_period (tenant_id, id),
            CONSTRAINT uq_bank_reconciliation UNIQUE (tenant_id, bank_account_id, statement_date),
            CONSTRAINT ck_bank_reconciliation_difference CHECK (difference_amount = statement_balance - book_balance),
            CONSTRAINT ck_bank_reconciliation_status CHECK (status IN ('draft', 'reconciled', 'disputed'))
        )
        """
    )
    op.execute("CREATE INDEX ix_reconciliation_account ON finance.bank_reconciliation (tenant_id, bank_account_id, statement_date)")
    op.execute("CREATE INDEX ix_reconciliation_period ON finance.bank_reconciliation (tenant_id, financial_period_id)")

    for table in ("ap_invoice", "ar_invoice", "bank_account", "payment", "payment_allocation", "bank_reconciliation"):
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

    # Resolve procurement references to Finance.
    deferred = [
        ("procurement.supplier_invoice", "finance.ap_invoice", "fk_supplier_invoice_ap", "(tenant_id, finance_ap_invoice_id)", "(tenant_id, id)"),
        ("procurement.supplier_payment_request", "finance.payment", "fk_payment_request_payment", "(tenant_id, finance_payment_id)", "(tenant_id, id)"),
    ]
    for source, target, name, columns, target_columns in deferred:
        op.execute(f"ALTER TABLE {source} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {target} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {source} ADD CONSTRAINT {name} FOREIGN KEY {columns} REFERENCES {target} {target_columns}")
        op.execute(f"ALTER TABLE {source} FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {target} FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.execute("ALTER TABLE procurement.supplier_payment_request DROP CONSTRAINT IF EXISTS fk_payment_request_payment")
    op.execute("ALTER TABLE procurement.supplier_invoice DROP CONSTRAINT IF EXISTS fk_supplier_invoice_ap")
    for table in ("bank_reconciliation", "payment_allocation", "payment", "bank_account", "ar_invoice", "ap_invoice"):
        op.execute(f"DROP TABLE IF EXISTS finance.{table}")
