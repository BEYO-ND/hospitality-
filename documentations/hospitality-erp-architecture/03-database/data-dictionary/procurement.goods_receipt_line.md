# `procurement.goods_receipt_line`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `goods_receipt_id` | `uuid` | Yes | FK → `procurement.goods_receipt.id` |
| `purchase_order_line_id` | `uuid` | No | FK → `procurement.purchase_order_line.id` |
| `line_no` | `integer` | Yes | — |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory.item.id` |
| `uom_id` | `uuid` | Yes | FK → `inventory.uom.id` |
| `location_id` | `uuid` | No | FK → `inventory.location.id`; must belong to receipt warehouse |
| `batch_id` | `uuid` | No | FK → `inventory.batch.id`; required for batch-tracked items |
| `received_quantity` | `numeric(18,4)` | Yes | — |
| `unit_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `total_cost` | `numeric(18,4)` | Yes | `received_quantity * unit_cost` |
| `stock_movement_id` | `uuid` | No | FK → `inventory.stock_movement.id` |
| `status` | `varchar(20)` | Yes | `planned`, `posted`, `reversed` |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, goods_receipt_id) → procurement.goods_receipt(tenant_id, property_id, id)`; `(tenant_id, property_id, purchase_order_line_id) → procurement.purchase_order_line(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, property_id, location_id) → inventory.location(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `uq_goods_receipt_line (tenant_id, goods_receipt_id, line_no)`; `uq_goods_receipt_line_scope_id (tenant_id, property_id, id)`; `ck_receipt_line_amounts (received_quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_receipt_line_status`.
**Indexes:** primary key; `ix_receipt_line_receipt (tenant_id, goods_receipt_id)`; `ix_receipt_line_order_line (tenant_id, purchase_order_line_id)`; `ix_receipt_line_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 receipt, optional order line/item/UOM/location/batch/movement; 1:N invoice lines; 1:N return lines.
**Business rules:** A line with a PO link cannot exceed the order line's outstanding quantity. Batch-tracked items require a batch; expiry-tracked items require an expiry date on that batch (DB-08). Posting stores the returned `stock_movement_id`; reversal creates a new movement and a new line status, never an update to a posted line.
