# `restaurant.order_line_tax`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `order_line_id` | `uuid` | Yes | FK → `restaurant.order_line.id` |
| `tax_code_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `calculation_order` | `integer` | Yes | Supports compound rules (R-09) |
| `tax_rate` | `numeric(12,6)` | Yes | Snapshot |
| `tax_amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, order_line_id) → restaurant.order_line(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_order_line_tax (tenant_id, order_line_id, tax_code_id, calculation_order)`; `ck_order_line_tax_amount (tax_rate >= 0 AND tax_amount >= 0)`.
**Indexes:** primary key; `ix_order_line_tax_line (tenant_id, order_line_id, calculation_order)`; `ix_order_line_tax_code (tenant_id, tax_code_id)`.
**Relationships:** N:1 order line; N:1 tax code.
**Business rules:** One row per tax component. Sum of `tax_amount` must equal `order_line.tax_amount`; enforced on write. Rows are immutable; no seeded jurisdictions or hardcoded rates (R-09).
