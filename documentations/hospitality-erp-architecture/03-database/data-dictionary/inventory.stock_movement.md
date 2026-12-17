# `inventory.stock_movement`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `idempotency_key` | `varchar(120)` | Yes | Unique per source module; blocks duplicate event posting |
| `movement_type` | `varchar(30)` | Yes | `receipt`, `issue`, `transfer_out`, `transfer_in`, `adjustment`, `count_adjustment`, `consumption`, `reversal` |
| `source_module` | `varchar(40)` | Yes | `procurement`, `restaurant`, `laundry`, `inventory`, `manual`, `other` |
| `source_id` | `uuid` | No | Aggregate id in owning module; API/event link, not a DB FK |
| `source_event_id` | `uuid` | No | Outbox event id |
| `item_id` | `uuid` | Yes | FK → `inventory.item.id` |
| `warehouse_id` | `uuid` | Yes | FK → `inventory.warehouse.id` |
| `location_id` | `uuid` | No | FK → `inventory.location.id` |
| `batch_id` | `uuid` | No | FK → `inventory.batch.id` |
| `uom_id` | `uuid` | Yes | FK → `inventory.uom.id` |
| `quantity` | `numeric(18,4)` | Yes | Signed: `+` increases stock, `-` decreases stock |
| `unit_cost` | `numeric(18,4)` | Yes | Tenant currency; cost snapshot |
| `total_cost` | `numeric(18,4)` | Yes | `quantity * unit_cost` |
| `transfer_group_id` | `uuid` | No | Links `transfer_out` to `transfer_in` |
| `reversal_of_movement_id` | `uuid` | No | Self FK for correction movements |
| `movement_date` | `date` | Yes | Business date |
| `posted_at` | `timestamptz` | Yes | — |
| `correlation_id` | `uuid` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `(tenant_id, property_id, location_id) → inventory.location(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, reversal_of_movement_id) → inventory.stock_movement(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_stock_movement_idempotency (tenant_id, source_module, idempotency_key)`; `uq_stock_movement_tenant_id (tenant_id, id)` for composite FKs; `uq_stock_movement_scope_id (tenant_id, property_id, id)`; `ck_movement_quantity (quantity <> 0)`; `ck_movement_cost (unit_cost >= 0)`; `ck_movement_balance_effect ((movement_type IN ('receipt','transfer_in') AND quantity > 0) OR (movement_type IN ('issue','transfer_out','consumption') AND quantity < 0) OR movement_type IN ('adjustment','count_adjustment','reversal'))`; `ck_movement_no_self_reversal (reversal_of_movement_id <> id)`.
**Indexes:** primary key; `ix_movement_item_date (tenant_id, item_id, movement_date DESC)`; `ix_movement_warehouse_date (tenant_id, warehouse_id, movement_date DESC)`; `ix_movement_batch (tenant_id, batch_id)`; `ix_movement_source (tenant_id, source_module, source_id)`; `ix_movement_transfer (tenant_id, transfer_group_id)`.
**Relationships:** N:1 item, warehouse, optional location/batch/UOM, optional reversed movement; 1:N cost layers; 1:1 optional balance update.
**Business rules:** Posted movements are immutable by trigger plus application policy; corrections create `reversal` or `adjustment` movements (BR-INV-03, DB-00 §7). A transfer writes two linked movements with the same `transfer_group_id`. Restaurant consumption and laundry movements arrive through approved interfaces; no direct cross-module writes. `unit_cost` for outbound movements is the valuation snapshot at posting time; weighted-average is used in v1 (R-04).
