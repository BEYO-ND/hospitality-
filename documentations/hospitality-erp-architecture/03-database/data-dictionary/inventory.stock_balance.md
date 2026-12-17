# `inventory.stock_balance`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `item_id` | `uuid` | Yes | FK → `inventory.item.id` |
| `warehouse_id` | `uuid` | Yes | FK → `inventory.warehouse.id` |
| `location_id` | `uuid` | No | — |
| `batch_id` | `uuid` | No | — |
| `quantity` | `numeric(18,4)` | Yes | Current on-hand quantity |
| `average_cost` | `numeric(18,4)` | Yes | Weighted-average cost snapshot |
| `total_cost` | `numeric(18,4)` | Yes | `quantity * average_cost` |
| `last_movement_id` | `uuid` | No | Last applied `stock_movement.id` |
| `updated_at` | `timestamptz` | Yes | — |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `(tenant_id, property_id, location_id) → inventory.location(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, last_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** expression unique `uq_stock_balance (tenant_id, item_id, warehouse_id, COALESCE(location_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(batch_id, '00000000-0000-0000-0000-000000000000'::uuid))`; `ck_balance_cost (average_cost >= 0)`.
**Indexes:** primary key; `ix_balance_item (tenant_id, item_id)`; `ix_balance_warehouse (tenant_id, warehouse_id)`; `ix_balance_batch (tenant_id, batch_id)`.
**Relationships:** N:1 item, warehouse, optional location/batch, last movement.
**Business rules:** Reconcilable projection of posted movements (BR-INV-04). When `item.property_id` is not null it must equal `stock_balance.property_id`; tenant-wide items may hold stock in multiple properties. Updated in the same transaction as `stock_movement`; direct application edits are forbidden. Reconciliation compares `SUM(quantity)` and `SUM(total_cost)` by scope against this table. `average_cost` is the weighted-average valuation in v1; a FIFO migration can add layer-based valuation without changing the movement ledger (R-04).
