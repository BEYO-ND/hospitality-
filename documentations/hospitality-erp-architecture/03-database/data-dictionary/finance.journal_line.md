# `finance.journal_line`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `accounting_book_id` | `uuid` | Yes | — |
| `journal_entry_id` | `uuid` | Yes | FK → `finance.journal_entry.id` |
| `line_no` | `integer` | Yes | — |
| `account_id` | `uuid` | Yes | FK → `finance.account.id` |
| `cost_center_id` | `uuid` | No | FK → `finance.cost_center.id` |
| `property_id` | `uuid` | No | FK → `property.property.id` |
| `department_id` | `uuid` | No | FK → `property.department.id` |
| `debit_amount` | `numeric(18,4)` | Yes | Default `0` |
| `credit_amount` | `numeric(18,4)` | Yes | Default `0` |
| `tax_code_id` | `uuid` | No | FK → `finance.tax_code.id` |
| `tax_rate` | `numeric(12,6)` | No | Snapshot, never re-read |
| `tax_amount` | `numeric(18,4)` | No | Snapshot, tenant currency |
| `description` | `text` | No | — |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `(tenant_id, account_id) → finance.account(tenant_id, id)`; `(tenant_id, cost_center_id) → finance.cost_center(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_journal_line (tenant_id, journal_entry_id, line_no)`; `uq_journal_line_tenant_id (tenant_id, id)` for composite FKs; `ck_journal_line_balance (debit_amount >= 0 AND credit_amount >= 0 AND ((debit_amount > 0 AND credit_amount = 0) OR (credit_amount > 0 AND debit_amount = 0)))`; `ck_journal_line_tax (tax_code_id IS NULL OR (tax_rate IS NOT NULL AND tax_rate >= 0))`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_journal_line_entry (tenant_id, journal_entry_id, line_no)`; `ix_journal_line_account (tenant_id, account_id, created_at DESC)`; `ix_journal_line_cost_center (tenant_id, cost_center_id)`.
**Relationships:** N:1 entry/book/account; N:1 optional cost centre/property/department/tax code; 1:N laundry exceptions.
**Business rules:** Resolves `laundry.linen_exception.finance_journal_line_id`. A line is immutable once its entry is posted. Tax rate and amount are snapshots (DB-00 §6); property/department carry profitability context.
