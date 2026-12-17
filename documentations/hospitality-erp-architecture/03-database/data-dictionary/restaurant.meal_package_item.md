# `restaurant.meal_package_item`

**Source:** `03-database/schema-definitions/meal-packages-recipes.md` (DB-07, ERD C07)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `meal_package_id` | `uuid` | Yes | FK → `restaurant.meal_package.id` |
| `menu_item_id` | `uuid` | Yes | FK → `restaurant.menu_item.id` |
| `quantity` | `numeric(18,4)` | Yes | — |
| `sort_order` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, meal_package_id) → restaurant.meal_package(tenant_id, property_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`.
**Constraints:** `uq_meal_package_item (tenant_id, meal_package_id, menu_item_id)`; `ck_meal_package_item_quantity (quantity > 0)`; `ck_meal_package_item_status`.
**Indexes:** primary key; `ix_package_item_package (tenant_id, meal_package_id, sort_order)`; `ix_package_item_menu_item (tenant_id, menu_item_id)`.
**Relationships:** N:1 meal package; N:1 menu item.
**Business rules:** This is the current editable composition. Adding, removing or changing an item appends a matching `meal_package_revision_item` set. Inactive items remain visible in revision history but are excluded from the current package.
