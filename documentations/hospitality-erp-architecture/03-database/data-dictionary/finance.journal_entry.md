# `finance.journal_entry`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `journal_number` | `varchar(40)` | Yes | Unique within book |
| `posting_date` | `date` | Yes | — |
| `description` | `text` | No | — |
| `source_module` | `varchar(40)` | Yes | `pms`, `guests`, `restaurant`, `procurement`, `inventory`, `laundry`, `hr`, `finance`, `other` |
| `source_id` | `uuid` | No | Aggregate id in owning module; not a DB FK |
| `idempotency_key` | `varchar(120)` | Yes | Unique per source module |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `reversed` |
| `reversal_of_journal_entry_id` | `uuid` | No | Self FK for corrections |
| `posted_by` | `uuid` | No | FK → `identity.user.id` |
| `posted_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, accounting_book_id, financial_period_id) → finance.financial_period(tenant_id, accounting_book_id, id)`; `(tenant_id, reversal_of_journal_entry_id) → finance.journal_entry(tenant_id, id)`; `posted_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_journal_number (tenant_id, accounting_book_id, journal_number)`; `uq_journal_idempotency (tenant_id, source_module, idempotency_key)`; `uq_journal_entry_tenant_id (tenant_id, id)` for composite FKs; `uq_journal_entry_scope_id (tenant_id, accounting_book_id, id)`; `ck_journal_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_journal_no_self_reversal (reversal_of_journal_entry_id <> id)`; `ck_journal_entry_status`. Application-enforced invariant: sum of debit amounts equals sum of credit amounts before posting (BR-ACC-03).
**Indexes:** primary key; `ix_journal_book_date (tenant_id, accounting_book_id, posting_date)`; `ix_journal_period (tenant_id, financial_period_id)`; `ix_journal_source (tenant_id, source_module, source_id)`.
**Relationships:** N:1 book/period, optional reversed entry; 1:N lines.
**Business rules:** Posting requires an open period and a balanced set of lines. Posted entries and lines are immutable by trigger plus application policy; corrections use a new reversal or adjustment entry (BR-ACC-04, DB-00 §7). Closed periods reject new postings (BR-ACC-05).
