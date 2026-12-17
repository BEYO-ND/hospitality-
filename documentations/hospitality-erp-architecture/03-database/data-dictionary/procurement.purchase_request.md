# `procurement.purchase_request`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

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

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `requested_by → identity.user(id)`.
**Constraints:** `uq_purchase_request_number (tenant_id, property_id, request_number)`; `uq_purchase_request_scope_id (tenant_id, property_id, id)`; `ck_purchase_request_status`.
**Indexes:** primary key; `ix_purchase_request_property (tenant_id, property_id)`; `ix_purchase_request_department (tenant_id, department_id)`; `ix_purchase_request_status (tenant_id, status)`.
**Relationships:** N:1 property, optional department, requesting user; 1:N lines; 1:N approvals; 1:N purchase orders.
**Business rules:** `department_id` records business ownership, not an R-12 authorization grant. Draft requests are editable; submitted requests are changed only by approval decisions or cancellation. An approved request may generate one or more purchase orders.
