# `restaurant.menu_item_recipe`

**Source:** `03-database/schema-definitions/meal-packages-recipes.md` (DB-07, ERD C07)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `menu_item_id` | `uuid` | Yes | FK → `restaurant.menu_item.id` |
| `recipe_version_id` | `uuid` | Yes | FK → `restaurant.recipe_version.id` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`; `(tenant_id, recipe_version_id) → restaurant.recipe_version(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_menu_item_recipe (tenant_id, menu_item_id, recipe_version_id, effective_from)`; `ck_menu_item_recipe_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_menu_item_recipe_status`.
**Indexes:** primary key; `ix_menu_item_recipe_item (tenant_id, menu_item_id, effective_from)`; `ix_menu_item_recipe_version (tenant_id, recipe_version_id)`.
**Relationships:** N:1 menu item; N:1 recipe version.
**Business rules:** Resolves which immutable recipe version applies to a menu item on a given date. If multiple active rows match, the latest `effective_from` wins. An order line snapshots `recipe_version_id` at ordering time, so later link changes do not rewrite history.
