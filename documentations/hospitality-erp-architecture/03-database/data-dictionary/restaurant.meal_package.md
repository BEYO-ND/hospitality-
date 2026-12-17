# `restaurant.meal_package`

**Source:** `03-database/schema-definitions/meal-packages-recipes.md` (DB-07, ERD C07)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `outlet_id` | `uuid` | Yes | FK → `restaurant.outlet.id` |
| `code` | `varchar(40)` | Yes | Unique within outlet |
| `name` | `varchar(160)` | Yes | — |
| `description` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `draft`, `active`, `inactive` |
| `current_price_amount` | `numeric(18,4)` | Yes | Editable in place; tenant currency |
| `current_revision_no` | `integer` | Yes | Default `0`; incremented on each edit |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `updated_by` | `uuid` | No | FK → `identity.user.id` |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `created_by`, `updated_by → identity.user(id)`.
**Constraints:** `uq_meal_package_code (tenant_id, outlet_id, code)`; `uq_meal_package_tenant_id (tenant_id, id)`; `uq_meal_package_scope_id (tenant_id, property_id, id)`; `ck_meal_package_price (current_price_amount >= 0)`; `ck_meal_package_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_meal_package_status`.
**Indexes:** primary key; `ix_meal_package_outlet (tenant_id, outlet_id)`; `ix_meal_package_code (tenant_id, outlet_id, code)`; `ix_meal_package_effective (tenant_id, effective_from, effective_to)`.
**Relationships:** N:1 outlet; N:1 optional tax code; 1:N revisions; 1:N current items.
**Business rules:** R-20 confirmed: this row is the editable current state. Every change to price, content or status appends a `meal_package_revision`; the current row is not replaced by a new package. Deleting a package is not allowed; set `status = 'inactive'`. No per-row currency column (R-07). Tax rate remains configurable (R-09).
