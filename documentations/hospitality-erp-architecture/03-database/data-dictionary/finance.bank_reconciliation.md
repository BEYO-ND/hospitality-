# `finance.bank_reconciliation`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `bank_account_id` | `uuid` | Yes | FK → `finance.bank_account.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `statement_date` | `date` | Yes | — |
| `statement_balance` | `numeric(18,4)` | Yes | Tenant currency |
| `book_balance` | `numeric(18,4)` | Yes | Tenant currency |
| `difference_amount` | `numeric(18,4)` | Yes | `statement_balance - book_balance` |
| `status` | `varchar(20)` | Yes | `draft`, `reconciled`, `disputed` |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, bank_account_id) → finance.bank_account(tenant_id, id)`; `(tenant_id, financial_period_id) → finance.financial_period(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_bank_reconciliation (tenant_id, bank_account_id, statement_date)`; `ck_bank_reconciliation_difference (difference_amount = statement_balance - book_balance)`; `ck_bank_reconciliation_status`.
**Indexes:** primary key; `ix_reconciliation_account (tenant_id, bank_account_id, statement_date DESC)`; `ix_reconciliation_period (tenant_id, financial_period_id)`.
**Relationships:** N:1 bank account/period.
**Business rules:** Supports cash/bank reconciliation with manually entered or internally imported statement balances. No external bank integration is modelled. A status of `reconciled` requires zero difference, enforced by application logic.
