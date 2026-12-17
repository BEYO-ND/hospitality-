# `procurement.supplier_payment_request`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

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

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, supplier_invoice_id) → procurement.supplier_invoice(tenant_id, property_id, id)`; `(tenant_id, finance_payment_id) → finance.payment(tenant_id, id)`; `approved_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_payment_request_number (tenant_id, property_id, request_number)`; `uq_payment_request_tenant_id (tenant_id, id)`; `ck_payment_request_amount (requested_amount > 0)`; `ck_payment_request_approval (status IN ('draft','submitted','cancelled') OR (approved_by IS NOT NULL AND approved_at IS NOT NULL))`; `ck_payment_request_status`.
**Indexes:** primary key; `ix_payment_request_property (tenant_id, property_id)`; `ix_payment_request_supplier (tenant_id, supplier_id)`; `ix_payment_request_invoice (tenant_id, supplier_invoice_id)`.
**Relationships:** N:1 property, legal entity, supplier, optional invoice/FI payment/approver.
**Business rules:** This is a request only. Finance executes the payment, stores `finance.payment` and emits the paid event; Procurement never writes cash/bank tables or calls a payment gateway. A request may cover one invoice or a supplier-level amount when `supplier_invoice_id` is null. Approved requests are immutable except for cancellation.
