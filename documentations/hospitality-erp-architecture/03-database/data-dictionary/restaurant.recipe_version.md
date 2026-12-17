# `restaurant.recipe_version`

**Source:** `03-database/schema-definitions/meal-packages-recipes.md` (DB-07, ERD C07)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `recipe_id` | `uuid` | Yes | FK → `restaurant.recipe.id` |
| `version_no` | `integer` | Yes | Monotonic per recipe |
| `yield_quantity` | `numeric(18,4)` | Yes | — |
| `uom_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.uom.id` |
| `instructions` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `draft`, `active`, `expired` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, recipe_id) → restaurant.recipe(tenant_id, property_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_recipe_version (tenant_id, recipe_id, version_no)`; `uq_recipe_version_tenant_id (tenant_id, id)` for composite FKs; `uq_recipe_version_scope_id (tenant_id, property_id, id)`; `ck_recipe_version_yield (yield_quantity > 0)`; `ck_recipe_version_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_recipe_version_status`.
**Indexes:** primary key; `ix_recipe_version_recipe (tenant_id, recipe_id, version_no)`; `ix_recipe_version_effective (tenant_id, property_id, effective_from, effective_to)`.
**Relationships:** N:1 recipe; 1:N ingredients; 1:N menu-item links; 1:N order lines in DB-06.
**Business rules:** Immutable once created (glossary). An `active` or `expired` version cannot be edited. Overlapping active versions of the same recipe are rejected. Historical order lines reference the exact version used (BR-RES-06).
