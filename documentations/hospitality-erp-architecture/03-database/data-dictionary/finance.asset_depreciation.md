# `finance.asset_depreciation`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `asset_id` | `uuid` | Yes | FK → `finance.asset.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `accumulated_amount` | `numeric(18,4)` | Yes | After this row |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |
| `status` | `varchar(20)` | Yes | `planned`, `posted`, `reversed` |
| `posted_at` | `timestamptz` | No | — |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, asset_id) → finance.asset(tenant_id, id)`; `(tenant_id, financial_period_id) → finance.financial_period(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`.
**Constraints:** `uq_asset_depreciation (tenant_id, asset_id, financial_period_id)`; `uq_asset_depreciation_tenant_id (tenant_id, id)`; `ck_depreciation_amount (amount > 0 AND accumulated_amount >= amount)`; `ck_depreciation_post (status <> 'posted' OR (journal_entry_id IS NOT NULL AND posted_at IS NOT NULL))`; `ck_depreciation_status`.
**Indexes:** primary key; `ix_depreciation_asset (tenant_id, asset_id, financial_period_id)`; `ix_depreciation_period (tenant_id, financial_period_id)`.
**Relationships:** N:1 asset/period/journal.
**Business rules:** Straight-line amounts are derived from `asset_category.useful_life_months` and `asset.acquisition_cost`. Posting creates a journal in the asset's book; a reversal creates a new row with `status = 'reversed'`, never an edit to a posted row.
