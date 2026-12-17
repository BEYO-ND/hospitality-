# `restaurant.ingredient_consumption`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `order_line_id` | `uuid` | Yes | FK → `restaurant.order_line.id` |
| `recipe_version_id` | `uuid` | No | Deferred FK → `restaurant.recipe_version.id` (DB-07) |
| `inventory_item_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.item.id` |
| `uom_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.uom.id` |
| `quantity` | `numeric(18,4)` | Yes | — |
| `unit_cost` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `stock_movement_id` | `uuid` | No | Tenant-aware FK confirmed by DB-08 → `inventory.stock_movement.id` |
| `status` | `varchar(20)` | Yes | `planned`, `consumed`, `reversed` |
| `correlation_id` | `uuid` | No | Links consumption event to stock movement |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, order_line_id) → restaurant.order_line(tenant_id, property_id, id)`; `(tenant_id, recipe_version_id) → restaurant.recipe_version(tenant_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `ck_ingredient_consumption_quantity (quantity > 0 AND unit_cost >= 0)`; `ck_ingredient_consumption_status`.
**Indexes:** primary key; `ix_ingredient_consumption_order_line (tenant_id, order_line_id)`; `ix_ingredient_consumption_item (tenant_id, inventory_item_id)`; `ix_ingredient_consumption_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 order line, optional recipe version, inventory item, UOM, stock movement.
**Business rules:** Implements food stock consumption from BR-RES-03. Restaurant records the planned/consumed fact; Inventory owns the immutable stock movement. A reversal creates a new row with `status = 'reversed'`; no update to posted consumption. Unit cost is snapshotted for food-cost reporting; valuation remains in Inventory (R-04).
