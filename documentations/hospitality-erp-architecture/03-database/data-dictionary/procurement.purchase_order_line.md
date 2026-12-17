# `procurement.purchase_order_line`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `purchase_order_id` | `uuid` | Yes | FK → `procurement.purchase_order.id` |
| `line_no` | `integer` | Yes | — |
| `inventory_item_id` | `uuid` | No | FK → `inventory.item.id`; required for goods lines |
| `description` | `varchar(255)` | Yes | — |
| `uom_id` | `uuid` | No | FK → `inventory.uom.id`; required for goods lines |
| `ordered_quantity` | `numeric(18,4)` | Yes | — |
| `received_quantity` | `numeric(18,4)` | Yes | Derived from posted receipts |
| `returned_quantity` | `numeric(18,4)` | Yes | Derived from posted returns |
| `unit_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `status` | `varchar(20)` | Yes | `open`, `closed`, `cancelled` |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, purchase_order_id) → procurement.purchase_order(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_purchase_order_line (tenant_id, purchase_order_id, line_no)`; `uq_purchase_order_line_scope_id (tenant_id, property_id, id)`; `ck_po_line_quantities (ordered_quantity > 0 AND received_quantity >= 0 AND returned_quantity >= 0 AND received_quantity <= ordered_quantity)`; `ck_po_line_cost (unit_cost >= 0)`; `ck_po_line_status`.
**Indexes:** primary key; `ix_po_line_order (tenant_id, purchase_order_id)`; `ix_po_line_item (tenant_id, inventory_item_id)`.
**Relationships:** N:1 order; N:1 optional item/UOM/tax code; 1:N receipt lines; 1:N invoice lines.
**Business rules:** Issued order lines are immutable. `received_quantity` and `returned_quantity` are derived only from posted goods receipts and supplier returns. An over-receipt is rejected by application logic before the inventory movement is emitted.
