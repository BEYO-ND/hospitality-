# `guests.folio_line_tax`

**Source:** `03-database/schema-definitions/guests-folios.md` (DB-05, ERD C05)
**Schema:** `guests`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `folio_id` | `uuid` | Yes | — |
| `folio_line_id` | `uuid` | Yes | FK → `guests.folio_line.id` |
| `tax_code_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `calculation_order` | `integer` | Yes | Supports compound tax rules (R-09) |
| `tax_rate` | `numeric(12,6)` | Yes | Snapshot, never a hardcoded constant |
| `tax_amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, folio_line_id) → guests.folio_line(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_folio_line_tax (tenant_id, folio_line_id, tax_code_id, calculation_order)`; `ck_folio_line_tax_amount (tax_amount >= 0 AND tax_rate >= 0)`.
**Indexes:** primary key; `ix_folio_line_tax_line (tenant_id, folio_line_id, calculation_order)`; `ix_folio_line_tax_code (tenant_id, tax_code_id)`.
**Relationships:** N:1 folio line; N:1 tax code.
**Business rules:** One row per applied tax component. The sum of `tax_amount` must equal `folio_line.tax_amount`; application enforces this on write. Rows are immutable. No jurisdiction-specific codes or rates are seeded (R-09).
