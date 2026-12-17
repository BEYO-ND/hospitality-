# `restaurant.recipe_version_ingredient`

**Source:** `03-database/schema-definitions/meal-packages-recipes.md` (DB-07, ERD C07)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `recipe_version_id` | `uuid` | Yes | FK → `restaurant.recipe_version.id` |
| `inventory_item_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.item.id` |
| `uom_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.uom.id` |
| `quantity` | `numeric(18,4)` | Yes | Quantity for the recipe yield |
| `unit_cost` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `waste_factor` | `numeric(12,6)` | Yes | Default `0`; fraction, tenant-defined |
| `sort_order` | `integer` | Yes | Default `0` |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, recipe_version_id) → restaurant.recipe_version(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`.
**Constraints:** `uq_recipe_version_ingredient (tenant_id, recipe_version_id, inventory_item_id)`; `ck_recipe_ingredient_quantity (quantity > 0 AND unit_cost >= 0 AND waste_factor >= 0)`.
**Indexes:** primary key; `ix_recipe_ingredient_version (tenant_id, recipe_version_id, sort_order)`; `ix_recipe_ingredient_item (tenant_id, inventory_item_id)`.
**Relationships:** N:1 recipe version; N:1 inventory item/UOM.
**Business rules:** Immutable ingredient snapshot. `quantity` is for the full stated yield; DB-06 scales it when recording `ingredient_consumption`. `unit_cost` is a snapshot for food-cost reporting; Inventory remains the valuation authority (R-04).
