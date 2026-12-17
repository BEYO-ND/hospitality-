# `procurement.supplier_invoice_line`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `supplier_invoice_id` | `uuid` | Yes | FK → `procurement.supplier_invoice.id` |
| `line_no` | `integer` | Yes | — |
| `purchase_order_line_id` | `uuid` | No | FK → `procurement.purchase_order_line.id` |
| `goods_receipt_line_id` | `uuid` | No | FK → `procurement.goods_receipt_line.id` |
| `inventory_item_id` | `uuid` | No | FK → `inventory.item.id`; optional for services |
| `description` | `varchar(255)` | Yes | — |
| `uom_id` | `uuid` | No | FK → `inventory.uom.id` |
| `quantity` | `numeric(18,4)` | Yes | — |
| `unit_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `tax_amount` | `numeric(18,4)` | Yes | Default `0`; tenant currency |
| `expense_account_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.account.id` |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, supplier_invoice_id) → procurement.supplier_invoice(tenant_id, property_id, id)`; `(tenant_id, property_id, purchase_order_line_id) → procurement.purchase_order_line(tenant_id, property_id, id)`; `(tenant_id, property_id, goods_receipt_line_id) → procurement.goods_receipt_line(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `(tenant_id, expense_account_id) → finance.account(tenant_id, id)`.
**Constraints:** `uq_supplier_invoice_line (tenant_id, supplier_invoice_id, line_no)`; `ck_invoice_line_amounts (quantity > 0 AND unit_cost >= 0 AND tax_amount >= 0)`.
**Indexes:** primary key; `ix_invoice_line_invoice (tenant_id, supplier_invoice_id)`; `ix_invoice_line_order_line (tenant_id, purchase_order_line_id)`; `ix_invoice_line_receipt_line (tenant_id, goods_receipt_line_id)`.
**Relationships:** N:1 invoice; N:1 optional order line, receipt line, item, UOM, tax code, expense account.
**Business rules:** Supports three-way matching by linking PO, receipt and invoice lines. Applied tax rates are snapshotted by Finance on posting (DB-00 §6); this line stores only the generic tax-code reference and amount. No hardcoded jurisdiction or rate (R-09).
