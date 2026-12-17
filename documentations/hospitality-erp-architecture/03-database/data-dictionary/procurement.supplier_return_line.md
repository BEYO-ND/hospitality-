# `procurement.supplier_return_line`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `supplier_return_id` | `uuid` | Yes | FK → `procurement.supplier_return.id` |
| `goods_receipt_line_id` | `uuid` | No | FK → `procurement.goods_receipt_line.id` |
| `line_no` | `integer` | Yes | — |
| `inventory_item_id` | `uuid` | Yes | FK → `inventory.item.id` |
| `uom_id` | `uuid` | Yes | FK → `inventory.uom.id` |
| `location_id` | `uuid` | No | FK → `inventory.location.id` |
| `batch_id` | `uuid` | No | FK → `inventory.batch.id` |
| `returned_quantity` | `numeric(18,4)` | Yes | Positive magnitude; movement is negative |
| `unit_cost` | `numeric(18,4)` | Yes | Valuation snapshot from Inventory |
| `total_cost` | `numeric(18,4)` | Yes | `returned_quantity * unit_cost` |
| `stock_movement_id` | `uuid` | No | FK → `inventory.stock_movement.id` |
| `status` | `varchar(20)` | Yes | `planned`, `posted`, `reversed` |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, supplier_return_id) → procurement.supplier_return(tenant_id, property_id, id)`; `(tenant_id, property_id, goods_receipt_line_id) → procurement.goods_receipt_line(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, property_id, location_id) → inventory.location(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `uq_supplier_return_line (tenant_id, supplier_return_id, line_no)`; `ck_return_line_amounts (returned_quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_return_line_status`.
**Indexes:** primary key; `ix_return_line_return (tenant_id, supplier_return_id)`; `ix_return_line_receipt_line (tenant_id, goods_receipt_line_id)`; `ix_return_line_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 return, optional receipt line/item/UOM/location/batch/movement.
**Business rules:** `returned_quantity` is a positive business quantity; Inventory records the negative signed movement. A return cannot exceed the received quantity net of earlier returns, enforced by application logic before posting. Batch and location must match the original receipt where one is linked.
