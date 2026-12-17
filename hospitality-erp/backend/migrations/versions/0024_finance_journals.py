"""Finance journals and ledger.

Revision ID: 0024_finance_journals
Revises: 0023_finance_foundation
Create Date: 2026-12-17
"""
from alembic import op

revision = "0024_finance_journals"
down_revision = "0023_finance_foundation"
branch_labels = None
depends_on = None

IMMUTABLE_ENTRY = """
CREATE OR REPLACE FUNCTION finance.prevent_posted_entry_change()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF OLD.status IN ('posted', 'reversed') THEN
            RAISE EXCEPTION 'posted journal entries are immutable';
        END IF;
        RETURN OLD;
    END IF;
    IF OLD.status IN ('posted', 'reversed') THEN
        -- Only the status marker may move from posted to reversed, nothing else.
        IF NEW.status = 'reversed'
           AND (to_jsonb(NEW) - 'status' - 'updated_at') = (to_jsonb(OLD) - 'status' - 'updated_at') THEN
            RETURN NEW;
        END IF;
        RAISE EXCEPTION 'posted journal entries are immutable';
    END IF;
    RETURN NEW;
END
$$
"""

IMMUTABLE_LINE = """
CREATE OR REPLACE FUNCTION finance.prevent_posted_line_change()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    entry_status varchar(20);
BEGIN
    SELECT status INTO entry_status FROM finance.journal_entry
     WHERE id = COALESCE(NEW.journal_entry_id, OLD.journal_entry_id);
    IF entry_status IN ('posted', 'reversed') THEN
        RAISE EXCEPTION 'lines of posted journal entries are immutable';
    END IF;
    RETURN COALESCE(NEW, OLD);
END
$$
"""

BALANCED = """
CREATE OR REPLACE FUNCTION finance.check_journal_balanced()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    line_count integer;
    total_debit numeric;
    total_credit numeric;
BEGIN
    IF NEW.status = 'posted' AND OLD.status IS DISTINCT FROM 'posted' THEN
        SELECT count(*), COALESCE(SUM(debit_amount), 0), COALESCE(SUM(credit_amount), 0)
          INTO line_count, total_debit, total_credit
          FROM finance.journal_line WHERE journal_entry_id = NEW.id;
        IF line_count = 0 THEN
            RAISE EXCEPTION 'journal entry % has no lines', NEW.id;
        END IF;
        IF total_debit <> total_credit THEN
            RAISE EXCEPTION 'journal entry % is not balanced (% <> %)', NEW.id, total_debit, total_credit;
        END IF;
    END IF;
    RETURN NEW;
END
$$
"""


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE finance.journal_entry (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            accounting_book_id uuid NOT NULL,
            financial_period_id uuid NOT NULL,
            journal_number varchar(40) NOT NULL,
            posting_date date NOT NULL,
            description text,
            source_module varchar(40) NOT NULL,
            source_id uuid,
            idempotency_key varchar(120) NOT NULL,
            status varchar(20) NOT NULL DEFAULT 'draft',
            reversal_of_journal_entry_id uuid,
            posted_by uuid REFERENCES identity."user" (id),
            posted_at timestamptz,
            created_by uuid NOT NULL REFERENCES identity."user" (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_journal_entry_book FOREIGN KEY (tenant_id, accounting_book_id) REFERENCES finance.accounting_book (tenant_id, id),
            CONSTRAINT fk_journal_entry_period FOREIGN KEY (tenant_id, accounting_book_id, financial_period_id) REFERENCES finance.financial_period (tenant_id, accounting_book_id, id),
            CONSTRAINT fk_journal_entry_reversal FOREIGN KEY (tenant_id, reversal_of_journal_entry_id) REFERENCES finance.journal_entry (tenant_id, id),
            CONSTRAINT uq_journal_number UNIQUE (tenant_id, accounting_book_id, journal_number),
            CONSTRAINT uq_journal_idempotency UNIQUE (tenant_id, source_module, idempotency_key),
            CONSTRAINT uq_journal_entry_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT uq_journal_entry_scope_id UNIQUE (tenant_id, accounting_book_id, id),
            CONSTRAINT ck_journal_post CHECK (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL)),
            CONSTRAINT ck_journal_no_self_reversal CHECK (reversal_of_journal_entry_id <> id),
            CONSTRAINT ck_journal_entry_status CHECK (status IN ('draft', 'posted', 'reversed'))
        )
        """
    )
    op.execute("CREATE INDEX ix_journal_book_date ON finance.journal_entry (tenant_id, accounting_book_id, posting_date)")
    op.execute("CREATE INDEX ix_journal_period ON finance.journal_entry (tenant_id, financial_period_id)")
    op.execute("CREATE INDEX ix_journal_source ON finance.journal_entry (tenant_id, source_module, source_id)")

    op.execute(
        """
        CREATE TABLE finance.journal_line (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            tenant_id uuid NOT NULL REFERENCES tenancy.tenant (id),
            accounting_book_id uuid NOT NULL,
            journal_entry_id uuid NOT NULL,
            line_no integer NOT NULL,
            account_id uuid NOT NULL,
            cost_center_id uuid,
            property_id uuid,
            department_id uuid,
            debit_amount numeric(18,4) NOT NULL DEFAULT 0,
            credit_amount numeric(18,4) NOT NULL DEFAULT 0,
            tax_code_id uuid,
            tax_rate numeric(12,6),
            tax_amount numeric(18,4),
            description text,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT fk_journal_line_book FOREIGN KEY (tenant_id, accounting_book_id) REFERENCES finance.accounting_book (tenant_id, id),
            CONSTRAINT fk_journal_line_entry FOREIGN KEY (tenant_id, journal_entry_id) REFERENCES finance.journal_entry (tenant_id, id),
            CONSTRAINT fk_journal_line_account FOREIGN KEY (tenant_id, account_id) REFERENCES finance.account (tenant_id, id),
            CONSTRAINT fk_journal_line_cost_center FOREIGN KEY (tenant_id, cost_center_id) REFERENCES finance.cost_center (tenant_id, id),
            CONSTRAINT fk_journal_line_property FOREIGN KEY (tenant_id, property_id) REFERENCES property.property (tenant_id, id),
            CONSTRAINT fk_journal_line_department FOREIGN KEY (tenant_id, property_id, department_id) REFERENCES property.department (tenant_id, property_id, id),
            CONSTRAINT fk_journal_line_tax_code FOREIGN KEY (tenant_id, tax_code_id) REFERENCES finance.tax_code (tenant_id, id),
            CONSTRAINT uq_journal_line UNIQUE (tenant_id, journal_entry_id, line_no),
            CONSTRAINT uq_journal_line_tenant_id UNIQUE (tenant_id, id),
            CONSTRAINT ck_journal_line_balance CHECK (
                debit_amount >= 0 AND credit_amount >= 0
                AND ((debit_amount > 0 AND credit_amount = 0) OR (credit_amount > 0 AND debit_amount = 0))
            ),
            CONSTRAINT ck_journal_line_tax CHECK (tax_code_id IS NULL OR (tax_rate IS NOT NULL AND tax_rate >= 0))
        )
        """
    )
    op.execute("CREATE INDEX ix_journal_line_entry ON finance.journal_line (tenant_id, journal_entry_id, line_no)")
    op.execute("CREATE INDEX ix_journal_line_account ON finance.journal_line (tenant_id, account_id, created_at)")
    op.execute("CREATE INDEX ix_journal_line_cost_center ON finance.journal_line (tenant_id, cost_center_id)")

    for table in ("journal_entry", "journal_line"):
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

    for statement in (IMMUTABLE_ENTRY, IMMUTABLE_LINE, BALANCED):
        op.execute(statement)
    op.execute(
        """
        CREATE TRIGGER trg_journal_entry_immutable
        BEFORE UPDATE OR DELETE ON finance.journal_entry
        FOR EACH ROW EXECUTE FUNCTION finance.prevent_posted_entry_change()
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_journal_line_immutable
        BEFORE UPDATE OR DELETE ON finance.journal_line
        FOR EACH ROW EXECUTE FUNCTION finance.prevent_posted_line_change()
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_journal_entry_balanced
        BEFORE UPDATE ON finance.journal_entry
        FOR EACH ROW EXECUTE FUNCTION finance.check_journal_balanced()
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS finance.journal_line")
    op.execute("DROP TABLE IF EXISTS finance.journal_entry")
    op.execute("DROP FUNCTION IF EXISTS finance.check_journal_balanced()")
    op.execute("DROP FUNCTION IF EXISTS finance.prevent_posted_line_change()")
    op.execute("DROP FUNCTION IF EXISTS finance.prevent_posted_entry_change()")
