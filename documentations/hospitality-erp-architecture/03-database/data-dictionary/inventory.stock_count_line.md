# `inventory.stock_count_line`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `stock_count_id` | `uuid` | Yes | FK → `inventory.stock_count.id` |
| `item_id` | `uuid` | Yes | FK → `inventory.item.id` |
| `location_id` | `uuid` | No | — |
| `batch_id` | `uuid` | No | — |
| `counted_quantity` | `numeric(18,4)` | Yes | — |
| `system_quantity` | `numeric(18,4)` | Yes | Snapshot at count time |
| `variance_quantity` | `numeric(18,4)` | Yes | `counted_quantity - system_quantity` |
| `unit_cost` | `numeric(18,4)` | Yes | Valuation snapshot |
| `adjustment_movement_id` | `uuid` | No | FK → `inventory.stock_movement.id` |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, stock_count_id) → inventory.stock_count(tenant_id, property_id, id)`; `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, property_id, location_id) → inventory.location(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, adjustment_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** expression unique `uq_stock_count_line (tenant_id, stock_count_id, item_id, COALESCE(location_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(batch_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_count_line_quantity (counted_quantity >= 0 AND system_quantity >= 0 AND unit_cost >= 0)`.
**Indexes:** primary key; `ix_count_line_count (tenant_id, stock_count_id)`; `ix_count_line_item (tenant_id, item_id)`; `ix_count_line_variance (tenant_id, variance_quantity)`.
**Relationships:** N:1 count, item, optional location/batch, adjustment movement.
**Business rules:** `system_quantity` is snapshotted when the line is added. When `item.property_id` is not null it must equal `stock_count_line.property_id`; tenant-wide items may be counted in multiple properties. Posting creates one `count_adjustment` movement per non-zero `variance_quantity`; the movement id is stored here. Lines become immutable once the count is posted.
