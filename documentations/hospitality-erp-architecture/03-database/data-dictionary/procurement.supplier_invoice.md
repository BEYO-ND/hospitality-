# `procurement.supplier_invoice`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id`; billed entity |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `purchase_order_id` | `uuid` | No | FK → `procurement.purchase_order.id` |
| `goods_receipt_id` | `uuid` | No | FK → `procurement.goods_receipt.id` |
| `invoice_number` | `varchar(80)` | Yes | Supplier's number |
| `invoice_date` | `date` | Yes | — |
| `due_date` | `date` | No | — |
| `status` | `varchar(20)` | Yes | `draft`, `submitted`, `approved`, `posted`, `paid`, `cancelled` |
| `total_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `tax_amount` | `numeric(18,4)` | Yes | Default `0`; tenant currency |
| `finance_ap_invoice_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.ap_invoice.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, purchase_order_id) → procurement.purchase_order(tenant_id, property_id, id)`; `(tenant_id, property_id, goods_receipt_id) → procurement.goods_receipt(tenant_id, property_id, id)`; `(tenant_id, finance_ap_invoice_id) → finance.ap_invoice(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_supplier_invoice_number (tenant_id, property_id, supplier_id, invoice_number)`; `uq_supplier_invoice_tenant_id (tenant_id, id)`; `uq_supplier_invoice_scope_id (tenant_id, property_id, id)`; `ck_invoice_dates (due_date IS NULL OR due_date >= invoice_date)`; `ck_invoice_amounts (total_amount >= 0 AND tax_amount >= 0)`; `ck_invoice_status`.
**Indexes:** primary key; `ix_supplier_invoice_property (tenant_id, property_id)`; `ix_supplier_invoice_supplier (tenant_id, supplier_id)`; `ix_supplier_invoice_order (tenant_id, purchase_order_id)`.
**Relationships:** N:1 property, legal entity, supplier, optional order/receipt/AP invoice; 1:N lines; 1:N payment requests.
**Business rules:** Procurement records and matches invoices; Finance alone posts AP journals and stores the resulting `finance.ap_invoice` id through an approved interface. `status = 'paid'` is set only from a Finance event. No payment gateway or external e-invoicing platform is introduced.
