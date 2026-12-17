# `restaurant.meal_package_revision_item`

**Source:** `03-database/schema-definitions/meal-packages-recipes.md` (DB-07, ERD C07)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `meal_package_revision_id` | `uuid` | Yes | FK → `restaurant.meal_package_revision.id` |
| `menu_item_id` | `uuid` | Yes | FK → `restaurant.menu_item.id` |
| `quantity` | `numeric(18,4)` | Yes | — |
| `unit_price_snapshot` | `numeric(18,4)` | Yes | Tenant currency at revision time |
| `sort_order` | `integer` | Yes | Default `0` |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, meal_package_revision_id) → restaurant.meal_package_revision(tenant_id, property_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`.
**Constraints:** `uq_package_revision_item (tenant_id, meal_package_revision_id, menu_item_id)`; `ck_package_revision_item (quantity > 0 AND unit_price_snapshot >= 0)`.
**Indexes:** primary key; `ix_package_revision_item_revision (tenant_id, meal_package_revision_id, sort_order)`; `ix_package_revision_item_menu_item (tenant_id, menu_item_id)`.
**Relationships:** N:1 revision; N:1 menu item.
**Business rules:** Immutable snapshot of package composition and component prices. Component price totals are for food-cost analysis; the package selling price is `meal_package_revision.price_amount`, which may differ because of bundle pricing.
