# `inventory.cost_layer`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `item_id` | `uuid` | Yes | — |
| `warehouse_id` | `uuid` | Yes | — |
| `batch_id` | `uuid` | No | — |
| `receipt_movement_id` | `uuid` | Yes | FK → `inventory.stock_movement.id` |
| `received_at` | `timestamptz` | Yes | — |
| `quantity_opening` | `numeric(18,4)` | Yes | — |
| `quantity_remaining` | `numeric(18,4)` | Yes | — |
| `unit_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `status` | `varchar(20)` | Yes | `open`, `exhausted`, `reversed` |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, item_id) → inventory.item(tenant_id, id)`; `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, receipt_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `uq_cost_layer_receipt (tenant_id, receipt_movement_id)`; `uq_cost_layer_tenant_id (tenant_id, id)`; `ck_cost_layer_quantity (quantity_opening > 0 AND quantity_remaining >= 0 AND quantity_remaining <= quantity_opening)`; `ck_cost_layer_cost (unit_cost >= 0)`.
**Indexes:** primary key; `ix_cost_layer_item (tenant_id, item_id, received_at)`; `ix_cost_layer_warehouse (tenant_id, warehouse_id)`; `ix_cost_layer_status (tenant_id, status)`.
**Relationships:** N:1 item, warehouse, optional batch, receipt movement.
**Business rules:** Future-proofing for FIFO (R-04). When `item.property_id` is not null it must equal `cost_layer.property_id`; tenant-wide items may have layers in multiple properties. Layers may be created for receipts in v1 for traceability, but outbound valuation uses weighted-average until FIFO is explicitly enabled. Layer consumption is derived from posted movements; no direct edits. A reversed receipt marks its layer `reversed`.
