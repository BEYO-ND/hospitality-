# `restaurant.waste_record`

**Source:** `03-database/schema-definitions/restaurant-pos.md` (DB-06, ERD C06)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `outlet_id` | `uuid` | Yes | FK → `restaurant.outlet.id` |
| `inventory_item_id` | `uuid` | No | Tenant-aware FK confirmed by DB-08 → `inventory.item.id` |
| `menu_item_id` | `uuid` | No | FK → `restaurant.menu_item.id` |
| `uom_id` | `uuid` | Yes | Tenant-aware FK confirmed by DB-08 → `inventory.uom.id` |
| `quantity` | `numeric(18,4)` | Yes | — |
| `unit_cost` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `reason` | `varchar(40)` | Yes | `spoilage`, `prep_error`, `expired`, `other` |
| `occurred_at` | `timestamptz` | Yes | — |
| `stock_movement_id` | `uuid` | No | Tenant-aware FK confirmed by DB-08 → `inventory.stock_movement.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, menu_item_id) → restaurant.menu_item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `ck_waste_quantity (quantity > 0 AND unit_cost >= 0)`; `ck_waste_reason`.
**Indexes:** primary key; `ix_waste_outlet (tenant_id, outlet_id, occurred_at DESC)`; `ix_waste_item (tenant_id, inventory_item_id)`; `ix_waste_reason (tenant_id, reason, occurred_at)`.
**Relationships:** N:1 outlet, optional inventory item/menu item, UOM, stock movement, creating user.
**Business rules:** Food waste from BR-RES-03 is recorded here; Inventory owns the corresponding stock movement. `unit_cost` is a snapshot for reporting, not a valuation recalculation. Waste is not a sale and emits no R-14 usage event.
