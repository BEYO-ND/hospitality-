# `finance.budget`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `cost_center_id` | `uuid` | No | FK → `finance.cost_center.id` |
| `account_id` | `uuid` | No | FK → `finance.account.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `status` | `varchar(20)` | Yes | `draft`, `approved`, `closed` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, financial_period_id) → finance.financial_period(tenant_id, id)`; `(tenant_id, cost_center_id) → finance.cost_center(tenant_id, id)`; `(tenant_id, account_id) → finance.account(tenant_id, id)`.
**Constraints:** expression unique `uq_budget (tenant_id, accounting_book_id, financial_period_id, COALESCE(cost_center_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(account_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_budget_amount (amount >= 0)`; `ck_budget_status`.
**Indexes:** primary key; `ix_budget_book (tenant_id, accounting_book_id)`; `ix_budget_period (tenant_id, financial_period_id)`.
**Relationships:** N:1 book/period, optional cost centre/account.
**Business rules:** Budgets are planning values, never postings. Actual amounts are compared against journal lines grouped by period, cost centre and account in an approved read model.
