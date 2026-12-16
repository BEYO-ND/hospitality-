# Logical Model — Procurement and Suppliers (C09)

**Document ID:** DB-09
**Status:** Logical model for review. ERD C09 is not generated until the full logical model is reviewed.
**Conventions:** See `00-database-conventions.md`.
**Boundary:** This group owns supplier masters, contacts, purchase requests, approvals, purchase orders, goods receipts, supplier invoices, returns, statements and payment requests. Inventory owns stock movements and balances; Finance owns AP journals, accounts, tax configuration and actual payments. Procurement sends approved effects through internal interfaces and the transactional outbox; it never writes directly to `inventory`, `finance` or `guests`. R-07 applies: all amounts are in the tenant currency with no per-row currency or FX tables. R-22 is applied: this schema does not add a laundry-provider subtype; DB-10 defines `laundry.provider` with a nullable FK here. No external laundry platform integration or QR/RFID is used.

Where a procurement line references an inventory item, a property-specific item must belong to the line's property; tenant-wide items may be used in any property. This property match is enforced by trigger/application policy because `inventory.item.property_id` is nullable. Inventory remains the stock valuation authority (R-04).

---

## 1. `procurement.supplier`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(200)` | Yes | Trading name |
| `legal_name` | `varchar(200)` | No | — |
| `supplier_type` | `varchar(30)` | Yes | `goods`, `services`, `both` |
| `tax_id` | `varchar(80)` | No | Data, not a tax-rate rule (R-09) |
| `payment_term_days` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `active`, `inactive`, `blocked` |
| `address` | `jsonb` | No | Structured address |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_supplier_code (tenant_id, code)`; `uq_supplier_tenant_id (tenant_id, id)` for composite FKs; `ck_supplier_type`; `ck_supplier_status`; `ck_payment_term_days (payment_term_days >= 0)`.
**Indexes:** primary key; `ix_supplier_code (tenant_id, code)`; `ix_supplier_status (tenant_id, status)`.
**Relationships:** 1:N contacts, requests, orders, receipts, invoices, returns, statements and payment requests; 1:N `inventory.batch` (DB-08).
**Business rules:** Resolves the DB-08 `inventory.batch.supplier_id` FK. Suppliers are tenant-wide masters; property and legal-entity context belong on transaction documents. Blocked suppliers cannot be selected on new requests or orders. No currency column is stored (R-07).

---

## 2. `procurement.supplier_contact`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `contact_name` | `varchar(160)` | Yes | — |
| `role` | `varchar(80)` | No | e.g. `sales`, `billing`, `logistics` |
| `email` | `varchar(255)` | No | — |
| `phone` | `varchar(80)` | No | — |
| `is_primary` | `boolean` | Yes | Default `false` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`.
**Constraints:** `ck_contact_channel (email IS NOT NULL OR phone IS NOT NULL)`; partial unique `uq_supplier_primary_contact (tenant_id, supplier_id) WHERE is_primary = true`.
**Indexes:** primary key; `ix_supplier_contact_supplier (tenant_id, supplier_id)`.
**Relationships:** N:1 supplier.
**Business rules:** Contacts are communication data only; they do not create users or portal access. No external integration is implied.

---

## 3. `procurement.purchase_request`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `department_id` | `uuid` | No | Owning department; FK → `property.department.id` |
| `request_number` | `varchar(40)` | Yes | Unique within property |
| `requested_by` | `uuid` | Yes | FK → `identity.user.id` |
| `needed_by` | `date` | No | — |
| `status` | `varchar(30)` | Yes | `draft`, `submitted`, `approved`, `rejected`, `ordered`, `cancelled` |
| `notes` | `text` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `requested_by → identity.user(id)`.
**Constraints:** `uq_purchase_request_number (tenant_id, property_id, request_number)`; `uq_purchase_request_scope_id (tenant_id, property_id, id)`; `ck_purchase_request_status`.
**Indexes:** primary key; `ix_purchase_request_property (tenant_id, property_id)`; `ix_purchase_request_department (tenant_id, department_id)`; `ix_purchase_request_status (tenant_id, status)`.
**Relationships:** N:1 property, optional department, requesting user; 1:N lines; 1:N approvals; 1:N purchase orders.
**Business rules:** `department_id` records business ownership, not an R-12 authorization grant. Draft requests are editable; submitted requests are changed only by approval decisions or cancellation. An approved request may generate one or more purchase orders.

---

## 4. `procurement.purchase_request_line`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `purchase_request_id` | `uuid` | Yes | FK → `procurement.purchase_request.id` |
| `line_no` | `integer` | Yes | — |
| `inventory_item_id` | `uuid` | No | FK → `inventory.item.id`; required for goods lines |
| `description` | `varchar(255)` | Yes | Used for services or unmatched goods |
| `uom_id` | `uuid` | No | FK → `inventory.uom.id`; required for goods lines |
| `quantity` | `numeric(18,4)` | Yes | — |
| `estimated_unit_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |
| `needed_by` | `date` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, purchase_request_id) → procurement.purchase_request(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_request_line (tenant_id, purchase_request_id, line_no)`; `ck_request_line_amounts (quantity > 0 AND estimated_unit_cost >= 0)`; `ck_request_goods_line (inventory_item_id IS NULL OR uom_id IS NOT NULL)`.
**Indexes:** primary key; `ix_request_line_request (tenant_id, purchase_request_id)`; `ix_request_line_item (tenant_id, inventory_item_id)`.
**Relationships:** N:1 request; N:1 optional inventory item/UOM/tax code.
**Business rules:** Goods lines carry both item and UOM; service lines may use description only. Estimated cost is planning data, not a posted price. Tax configuration is generic (R-09) and the reference is confirmed by DB-11.

---

## 5. `procurement.purchase_order`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id`; buying entity |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `purchase_request_id` | `uuid` | No | FK → `procurement.purchase_request.id` |
| `amends_purchase_order_id` | `uuid` | No | Self FK for amendments |
| `order_number` | `varchar(40)` | Yes | Unique within property |
| `order_date` | `date` | Yes | — |
| `expected_date` | `date` | No | — |
| `status` | `varchar(30)` | Yes | `draft`, `pending_approval`, `approved`, `issued`, `partially_received`, `received`, `closed`, `cancelled` |
| `total_amount` | `numeric(18,4)` | Yes | Snapshot of line totals, tenant currency |
| `issued_by` | `uuid` | No | FK → `identity.user.id` |
| `issued_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, purchase_request_id) → procurement.purchase_request(tenant_id, property_id, id)`; `(tenant_id, amends_purchase_order_id) → procurement.purchase_order(tenant_id, id)`; `issued_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_purchase_order_number (tenant_id, property_id, order_number)`; `uq_purchase_order_tenant_id (tenant_id, id)`; `uq_purchase_order_scope_id (tenant_id, property_id, id)`; `ck_purchase_order_dates (expected_date IS NULL OR expected_date >= order_date)`; `ck_purchase_order_amount (total_amount >= 0)`; `ck_purchase_order_issue (status IN ('draft','pending_approval','cancelled') OR (issued_by IS NOT NULL AND issued_at IS NOT NULL))`; `ck_purchase_order_status`.
**Indexes:** primary key; `ix_purchase_order_property (tenant_id, property_id)`; `ix_purchase_order_supplier (tenant_id, supplier_id)`; `ix_purchase_order_request (tenant_id, purchase_request_id)`; `ix_purchase_order_status (tenant_id, status)`.
**Relationships:** N:1 property, legal entity, supplier, optional request/amended order; 1:N lines, approvals, receipts and invoices.
**Business rules:** `legal_entity_id` is resolved from the active property↔legal-entity mapping (DB-02) and snapshotted here. Draft and pending-approval orders are editable; an issued order is immutable and changes use a new amending order. Cancellation does not delete history. No direct Inventory or Finance writes occur.

---

## 6. `procurement.purchase_order_line`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, purchase_order_id) → procurement.purchase_order(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_purchase_order_line (tenant_id, purchase_order_id, line_no)`; `uq_purchase_order_line_scope_id (tenant_id, property_id, id)`; `ck_po_line_quantities (ordered_quantity > 0 AND received_quantity >= 0 AND returned_quantity >= 0 AND received_quantity <= ordered_quantity)`; `ck_po_line_cost (unit_cost >= 0)`; `ck_po_line_status`.
**Indexes:** primary key; `ix_po_line_order (tenant_id, purchase_order_id)`; `ix_po_line_item (tenant_id, inventory_item_id)`.
**Relationships:** N:1 order; N:1 optional item/UOM/tax code; 1:N receipt lines; 1:N invoice lines.
**Business rules:** Issued order lines are immutable. `received_quantity` and `returned_quantity` are derived only from posted goods receipts and supplier returns. An over-receipt is rejected by application logic before the inventory movement is emitted.

---

## 7. `procurement.purchase_approval`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `purchase_request_id` | `uuid` | No | FK → `procurement.purchase_request.id` |
| `purchase_order_id` | `uuid` | No | FK → `procurement.purchase_order.id` |
| `step_no` | `integer` | Yes | — |
| `approver_id` | `uuid` | Yes | FK → `identity.user.id` |
| `decision` | `varchar(20)` | Yes | `pending`, `approved`, `rejected` |
| `decided_at` | `timestamptz` | No | — |
| `comments` | `text` | No | — |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, purchase_request_id) → procurement.purchase_request(tenant_id, property_id, id)`; `(tenant_id, property_id, purchase_order_id) → procurement.purchase_order(tenant_id, property_id, id)`; `approver_id → identity.user(id)`.
**Constraints:** `ck_approval_target ((purchase_request_id IS NOT NULL AND purchase_order_id IS NULL) OR (purchase_request_id IS NULL AND purchase_order_id IS NOT NULL))`; `ck_approval_decision (decision <> 'pending' OR decided_at IS NULL)`; partial unique `uq_request_approval_step (tenant_id, purchase_request_id, step_no) WHERE purchase_request_id IS NOT NULL`; partial unique `uq_order_approval_step (tenant_id, purchase_order_id, step_no) WHERE purchase_order_id IS NOT NULL`.
**Indexes:** primary key; `ix_approval_request (tenant_id, purchase_request_id)`; `ix_approval_order (tenant_id, purchase_order_id)`; `ix_approval_approver (tenant_id, approver_id)`.
**Relationships:** N:1 request or order; N:1 approver.
**Business rules:** Exactly one target must be set. This is the domain approval required by DB-03; the generic sensitive-action gate does not replace it. Approval history is append-only: a changed decision creates a new step or a new approval record. Every decision is also written to `audit`.

---

## 8. `procurement.goods_receipt`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id`; receiving entity |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `purchase_order_id` | `uuid` | No | FK → `procurement.purchase_order.id` |
| `warehouse_id` | `uuid` | Yes | FK → `inventory.warehouse.id` |
| `receipt_number` | `varchar(40)` | Yes | Unique within property |
| `received_at` | `timestamptz` | Yes | — |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `cancelled` |
| `posted_by` | `uuid` | No | FK → `identity.user.id` |
| `posted_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, purchase_order_id) → procurement.purchase_order(tenant_id, property_id, id)`; `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `posted_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_goods_receipt_number (tenant_id, property_id, receipt_number)`; `uq_goods_receipt_tenant_id (tenant_id, id)`; `uq_goods_receipt_scope_id (tenant_id, property_id, id)`; `ck_goods_receipt_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_goods_receipt_status`.
**Indexes:** primary key; `ix_goods_receipt_property (tenant_id, property_id)`; `ix_goods_receipt_order (tenant_id, purchase_order_id)`; `ix_goods_receipt_supplier (tenant_id, supplier_id)`.
**Relationships:** N:1 property, legal entity, supplier, optional order, warehouse; 1:N lines.
**Business rules:** Posting is the only transition that creates stock: one `inventory.stock_movement` per line with `source_module = 'procurement'`, `source_id = goods_receipt_line.id` and a unique idempotency key. The posted receipt becomes immutable; corrections use supplier returns or reversal movements. `legal_entity_id` is snapshotted from the active property mapping.

---

## 9. `procurement.goods_receipt_line`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, goods_receipt_id) → procurement.goods_receipt(tenant_id, property_id, id)`; `(tenant_id, property_id, purchase_order_line_id) → procurement.purchase_order_line(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, property_id, location_id) → inventory.location(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `uq_goods_receipt_line (tenant_id, goods_receipt_id, line_no)`; `uq_goods_receipt_line_scope_id (tenant_id, property_id, id)`; `ck_receipt_line_amounts (received_quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_receipt_line_status`.
**Indexes:** primary key; `ix_receipt_line_receipt (tenant_id, goods_receipt_id)`; `ix_receipt_line_order_line (tenant_id, purchase_order_line_id)`; `ix_receipt_line_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 receipt, optional order line/item/UOM/location/batch/movement; 1:N invoice lines; 1:N return lines.
**Business rules:** A line with a PO link cannot exceed the order line's outstanding quantity. Batch-tracked items require a batch; expiry-tracked items require an expiry date on that batch (DB-08). Posting stores the returned `stock_movement_id`; reversal creates a new movement and a new line status, never an update to a posted line.

---

## 10. `procurement.supplier_invoice`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, purchase_order_id) → procurement.purchase_order(tenant_id, property_id, id)`; `(tenant_id, property_id, goods_receipt_id) → procurement.goods_receipt(tenant_id, property_id, id)`; `(tenant_id, finance_ap_invoice_id) → finance.ap_invoice(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_supplier_invoice_number (tenant_id, property_id, supplier_id, invoice_number)`; `uq_supplier_invoice_tenant_id (tenant_id, id)`; `uq_supplier_invoice_scope_id (tenant_id, property_id, id)`; `ck_invoice_dates (due_date IS NULL OR due_date >= invoice_date)`; `ck_invoice_amounts (total_amount >= 0 AND tax_amount >= 0)`; `ck_invoice_status`.
**Indexes:** primary key; `ix_supplier_invoice_property (tenant_id, property_id)`; `ix_supplier_invoice_supplier (tenant_id, supplier_id)`; `ix_supplier_invoice_order (tenant_id, purchase_order_id)`.
**Relationships:** N:1 property, legal entity, supplier, optional order/receipt/AP invoice; 1:N lines; 1:N payment requests.
**Business rules:** Procurement records and matches invoices; Finance alone posts AP journals and stores the resulting `finance.ap_invoice` id through an approved interface. `status = 'paid'` is set only from a Finance event. No payment gateway or external e-invoicing platform is introduced.

---

## 11. `procurement.supplier_invoice_line`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, supplier_invoice_id) → procurement.supplier_invoice(tenant_id, property_id, id)`; `(tenant_id, property_id, purchase_order_line_id) → procurement.purchase_order_line(tenant_id, property_id, id)`; `(tenant_id, property_id, goods_receipt_line_id) → procurement.goods_receipt_line(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`; `(tenant_id, expense_account_id) → finance.account(tenant_id, id)`.
**Constraints:** `uq_supplier_invoice_line (tenant_id, supplier_invoice_id, line_no)`; `ck_invoice_line_amounts (quantity > 0 AND unit_cost >= 0 AND tax_amount >= 0)`.
**Indexes:** primary key; `ix_invoice_line_invoice (tenant_id, supplier_invoice_id)`; `ix_invoice_line_order_line (tenant_id, purchase_order_line_id)`; `ix_invoice_line_receipt_line (tenant_id, goods_receipt_line_id)`.
**Relationships:** N:1 invoice; N:1 optional order line, receipt line, item, UOM, tax code, expense account.
**Business rules:** Supports three-way matching by linking PO, receipt and invoice lines. Applied tax rates are snapshotted by Finance on posting (DB-00 §6); this line stores only the generic tax-code reference and amount. No hardcoded jurisdiction or rate (R-09).

---

## 12. `procurement.supplier_return`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `goods_receipt_id` | `uuid` | No | FK → `procurement.goods_receipt.id` |
| `return_number` | `varchar(40)` | Yes | Unique within property |
| `returned_at` | `timestamptz` | Yes | — |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `cancelled` |
| `posted_by` | `uuid` | No | FK → `identity.user.id` |
| `posted_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, goods_receipt_id) → procurement.goods_receipt(tenant_id, property_id, id)`; `posted_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_supplier_return_number (tenant_id, property_id, return_number)`; `uq_supplier_return_tenant_id (tenant_id, id)`; `uq_supplier_return_scope_id (tenant_id, property_id, id)`; `ck_supplier_return_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_supplier_return_status`.
**Indexes:** primary key; `ix_supplier_return_property (tenant_id, property_id)`; `ix_supplier_return_supplier (tenant_id, supplier_id)`.
**Relationships:** N:1 property, legal entity, supplier, optional receipt; 1:N lines.
**Business rules:** Posting emits a negative `inventory.stock_movement` per line through the approved Inventory interface. Posted returns are immutable; mistakes are corrected by a new receipt or reversal, not by editing the return.

---

## 13. `procurement.supplier_return_line`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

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
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id, supplier_return_id) → procurement.supplier_return(tenant_id, property_id, id)`; `(tenant_id, property_id, goods_receipt_line_id) → procurement.goods_receipt_line(tenant_id, property_id, id)`; `(tenant_id, inventory_item_id) → inventory.item(tenant_id, id)`; `(tenant_id, uom_id) → inventory.uom(tenant_id, id)`; `(tenant_id, property_id, location_id) → inventory.location(tenant_id, property_id, id)`; `(tenant_id, property_id, batch_id) → inventory.batch(tenant_id, property_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `uq_supplier_return_line (tenant_id, supplier_return_id, line_no)`; `ck_return_line_amounts (returned_quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_return_line_status`.
**Indexes:** primary key; `ix_return_line_return (tenant_id, supplier_return_id)`; `ix_return_line_receipt_line (tenant_id, goods_receipt_line_id)`; `ix_return_line_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 return, optional receipt line/item/UOM/location/batch/movement.
**Business rules:** `returned_quantity` is a positive business quantity; Inventory records the negative signed movement. A return cannot exceed the received quantity net of earlier returns, enforced by application logic before posting. Batch and location must match the original receipt where one is linked.

---

## 14. `procurement.supplier_statement`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `statement_number` | `varchar(80)` | Yes | Supplier's statement reference |
| `period_start` | `date` | Yes | — |
| `period_end` | `date` | Yes | — |
| `statement_date` | `date` | Yes | — |
| `total_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `status` | `varchar(20)` | Yes | `received`, `reconciled`, `disputed` |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_supplier_statement (tenant_id, property_id, supplier_id, statement_number)`; `ck_statement_period (period_end >= period_start AND statement_date >= period_end)`; `ck_statement_amount (total_amount >= 0)`; `ck_statement_status`.
**Indexes:** primary key; `ix_statement_supplier (tenant_id, supplier_id)`; `ix_statement_period (tenant_id, period_start, period_end)`.
**Relationships:** N:1 property, legal entity, supplier.
**Business rules:** Statements are reconciliation inputs, not accounting postings. Application logic compares the statement to invoices and payment requests for the same supplier, property and legal entity. No supplier portal or external EDI integration is introduced.

---

## 15. `procurement.supplier_payment_request`

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id`; paying entity |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `supplier_invoice_id` | `uuid` | No | FK → `procurement.supplier_invoice.id` |
| `request_number` | `varchar(40)` | Yes | Unique within property |
| `requested_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `due_date` | `date` | No | — |
| `status` | `varchar(30)` | Yes | `draft`, `submitted`, `approved`, `sent_to_finance`, `paid`, `cancelled` |
| `finance_payment_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.payment.id` |
| `approved_by` | `uuid` | No | FK → `identity.user.id` |
| `approved_at` | `timestamptz` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` / `updated_at` | `timestamptz` | Yes | — |

**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, supplier_invoice_id) → procurement.supplier_invoice(tenant_id, property_id, id)`; `(tenant_id, finance_payment_id) → finance.payment(tenant_id, id)`; `approved_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_payment_request_number (tenant_id, property_id, request_number)`; `uq_payment_request_tenant_id (tenant_id, id)`; `ck_payment_request_amount (requested_amount > 0)`; `ck_payment_request_approval (status IN ('draft','submitted','cancelled') OR (approved_by IS NOT NULL AND approved_at IS NOT NULL))`; `ck_payment_request_status`.
**Indexes:** primary key; `ix_payment_request_property (tenant_id, property_id)`; `ix_payment_request_supplier (tenant_id, supplier_id)`; `ix_payment_request_invoice (tenant_id, supplier_invoice_id)`.
**Relationships:** N:1 property, legal entity, supplier, optional invoice/FI payment/approver.
**Business rules:** This is a request only. Finance executes the payment, stores `finance.payment` and emits the paid event; Procurement never writes cash/bank tables or calls a payment gateway. A request may cover one invoice or a supplier-level amount when `supplier_invoice_id` is null. Approved requests are immutable except for cancellation.

---

## 16. Review checklist for C09

- [x] Resolves the DB-08 FK from `inventory.batch.supplier_id` to `procurement.supplier`.
- [x] Supplier master, contacts, requests, approvals, POs, receipts, invoices, returns, statements and payment requests are covered (module G scope).
- [x] Purchase-order approval is a domain approval record, not the generic sensitive-action gate (DB-03).
- [x] Goods receipts and supplier returns create inventory effects only through approved interfaces with idempotent outbox events (BR-INT-02, BR-INT-07/09).
- [x] Inventory remains the stock and valuation authority; no direct writes to `inventory.stock_movement` or `inventory.stock_balance` (R-04).
- [x] Finance alone owns journals, AP postings, accounts, tax configuration and payments; Procurement stores confirmed cross-module references only (BR-INT-05).
- [x] Legal entity is derived from the explicit property mapping and snapshotted on PO/receipt/invoice/return/statement/payment request (DB-02).
- [x] Single tenant currency; no FX tables, per-row currency or payment gateway (R-07).
- [x] Generic tax-code references with no hardcoded rates or jurisdictions (R-09).
- [x] No QR/RFID and no external laundry platform integration; R-22's native provider with optional supplier FK is defined in DB-10.
- [x] Tenant-aware FKs to `finance.tax_code`, `finance.account`, `finance.ap_invoice` and `finance.payment` confirmed by DB-11 (`03-database/schema-definitions/finance.md`).
- [ ] Entity names approved before C09 ERD is drawn.
