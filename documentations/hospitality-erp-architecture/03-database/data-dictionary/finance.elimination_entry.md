# `finance.elimination_entry`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `consolidation_group_id` | `uuid` | Yes | FK → `finance.consolidation_group.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `intercompany_transaction_id` | `uuid` | No | FK → `finance.intercompany_transaction.id` |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `description` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `reversed` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, consolidation_group_id) → finance.consolidation_group(tenant_id, id)`; `(tenant_id, financial_period_id) → finance.financial_period(tenant_id, id)`; `(tenant_id, intercompany_transaction_id) → finance.intercompany_transaction(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** expression unique `uq_elimination_entry (tenant_id, consolidation_group_id, financial_period_id, COALESCE(intercompany_transaction_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_elimination_amount (amount > 0)`; `ck_elimination_status`.
**Indexes:** primary key; `ix_elimination_group (tenant_id, consolidation_group_id, financial_period_id)`; `ix_elimination_intercompany (tenant_id, intercompany_transaction_id)`.
**Relationships:** N:1 group/period, optional intercompany transaction/journal.
**Business rules:** Implements BR-ACC-09. Elimination journals are posted to a consolidation book and remain immutable; a reversal creates a new row. P&L, balance sheet and cash flow are derived from these posted books in reporting read models, not from tables in this schema.
