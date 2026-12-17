# `finance.financial_period`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `year` | `integer` | Yes | Calendar year |
| `month` | `integer` | Yes | 1–12 |
| `start_date` | `date` | Yes | First day of the month |
| `end_date` | `date` | Yes | Last day of the month |
| `status` | `varchar(20)` | Yes | `open`, `closed`, `locked` |
| `closed_at` | `timestamptz` | No | — |
| `closed_by` | `uuid` | No | FK → `identity.user.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `closed_by → identity.user(id)`.
**Constraints:** `uq_financial_period (tenant_id, accounting_book_id, year, month)`; `uq_financial_period_tenant_id (tenant_id, id)` for composite FKs; `uq_financial_period_scope_id (tenant_id, accounting_book_id, id)`; `ck_financial_period_month (month BETWEEN 1 AND 12)`; `ck_financial_period_dates (start_date <= end_date AND EXTRACT(YEAR FROM start_date) = year AND EXTRACT(MONTH FROM start_date) = month)`; `ck_period_close (status = 'open' OR (closed_at IS NOT NULL AND closed_by IS NOT NULL))`; `ck_financial_period_status`.
**Indexes:** primary key; `ix_financial_period_book (tenant_id, accounting_book_id, year, month)`; `ix_financial_period_status (tenant_id, status)`.
**Relationships:** N:1 accounting book; 1:N journals, reconciliations, budgets, depreciation and eliminations.
**Business rules:** R-08 is encoded here: 12 monthly periods per calendar year, no custom starts and no 13th period. Closed and locked periods reject new postings; reopening requires an audited administrative action, not a silent edit.
