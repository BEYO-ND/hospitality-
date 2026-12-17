# `operations.work_order_line`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `work_order_id` | `uuid` | Yes | FK → `operations.work_order.id` |
| `line_no` | `integer` | Yes | — |
| `description` | `varchar(255)` | Yes | — |
| `labor_hours` | `numeric(10,2)` | No | — |
| `labor_rate` | `numeric(18,4)` | No | Tenant currency |
| `part_item_id` | `uuid` | No | FK → `inventory.item.id` |
| `quantity` | `numeric(12,4)` | No | — |
| `unit_cost` | `numeric(18,4)` | No | Tenant currency |
| `line_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `stock_movement_id` | `uuid` | No | FK → `inventory.stock_movement.id`; returned by Inventory |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, work_order_id) → operations.work_order(tenant_id, property_id, id)`; `(tenant_id, part_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `uq_work_order_line (tenant_id, work_order_id, line_no)`; `ck_work_order_line_amounts (line_cost >= 0 AND (labor_hours IS NULL OR labor_hours >= 0) AND (labor_rate IS NULL OR labor_rate >= 0) AND (quantity IS NULL OR quantity >= 0) AND (unit_cost IS NULL OR unit_cost >= 0))`; application-enforced invariant: `part_item_id` requires `quantity` and `unit_cost`.
**Indexes:** primary key; `ix_work_order_line_work_order (tenant_id, work_order_id, line_no)`; `ix_work_order_line_item (tenant_id, part_item_id)`; `ix_work_order_line_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 work order, optional item/movement.
**Business rules:** Part consumption is requested from Inventory through an approved interface; this line stores only the returned `stock_movement_id`. Sum of `line_cost` must equal `work_order.total_cost`, enforced on write. A completed work order's lines are immutable.
