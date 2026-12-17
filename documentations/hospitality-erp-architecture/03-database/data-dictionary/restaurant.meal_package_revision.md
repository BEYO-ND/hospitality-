# `restaurant.meal_package_revision`

**Source:** `03-database/schema-definitions/meal-packages-recipes.md` (DB-07, ERD C07)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `meal_package_id` | `uuid` | Yes | FK → `restaurant.meal_package.id` |
| `revision_no` | `integer` | Yes | Monotonic per package |
| `code_snapshot` | `varchar(40)` | Yes | — |
| `name_snapshot` | `varchar(160)` | Yes | — |
| `description_snapshot` | `text` | No | — |
| `price_amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `tax_code_id` | `uuid` | No | Snapshot FK confirmed by DB-11 → `finance.tax_code.id` |
| `status_snapshot` | `varchar(20)` | Yes | — |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `change_reason` | `varchar(160)` | No | — |
| `changed_by` | `uuid` | Yes | FK → `identity.user.id` |
| `changed_at` | `timestamptz` | Yes | — |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, meal_package_id) → restaurant.meal_package(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `changed_by → identity.user(id)`.
**Constraints:** `uq_meal_package_revision (tenant_id, meal_package_id, revision_no)`; `uq_meal_package_revision_tenant_id (tenant_id, id)` for composite FKs; `uq_meal_package_revision_scope_id (tenant_id, property_id, id)`; `ck_meal_package_revision_price (price_amount >= 0)`; `ck_meal_package_revision_dates (effective_to IS NULL OR effective_to >= effective_from)`.
**Indexes:** primary key; `ix_package_revision_package (tenant_id, meal_package_id, revision_no)`; `ix_package_revision_changed (tenant_id, changed_at DESC)`.
**Relationships:** N:1 meal package; 1:N revision items; 1:N order lines in DB-06.
**Business rules:** Append-only and immutable. Revision 1 is written when the package is created; every subsequent edit writes the next revision in the same transaction as the current-row update. An order line may reference the revision that was current when ordered, but the line's own snapshot remains authoritative (BR-RES-06). This is history, not an immutable-current-version scheme.
