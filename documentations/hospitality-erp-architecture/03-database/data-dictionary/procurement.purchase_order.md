# `procurement.purchase_order`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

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

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, purchase_request_id) → procurement.purchase_request(tenant_id, property_id, id)`; `(tenant_id, amends_purchase_order_id) → procurement.purchase_order(tenant_id, id)`; `issued_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_purchase_order_number (tenant_id, property_id, order_number)`; `uq_purchase_order_tenant_id (tenant_id, id)`; `uq_purchase_order_scope_id (tenant_id, property_id, id)`; `ck_purchase_order_dates (expected_date IS NULL OR expected_date >= order_date)`; `ck_purchase_order_amount (total_amount >= 0)`; `ck_purchase_order_issue (status IN ('draft','pending_approval','cancelled') OR (issued_by IS NOT NULL AND issued_at IS NOT NULL))`; `ck_purchase_order_status`.
**Indexes:** primary key; `ix_purchase_order_property (tenant_id, property_id)`; `ix_purchase_order_supplier (tenant_id, supplier_id)`; `ix_purchase_order_request (tenant_id, purchase_request_id)`; `ix_purchase_order_status (tenant_id, status)`.
**Relationships:** N:1 property, legal entity, supplier, optional request/amended order; 1:N lines, approvals, receipts and invoices.
**Business rules:** `legal_entity_id` is resolved from the active property↔legal-entity mapping (DB-02) and snapshotted here. Draft and pending-approval orders are editable; an issued order is immutable and changes use a new amending order. Cancellation does not delete history. No direct Inventory or Finance writes occur.
