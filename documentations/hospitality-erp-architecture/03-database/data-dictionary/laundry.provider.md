# `laundry.provider`

**Source:** `03-database/schema-definitions/laundry.md` (DB-10, ERD C10)
**Schema:** `laundry`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(200)` | Yes | — |
| `supplier_id` | `uuid` | No | FK → `procurement.supplier.id`; AP/payment link (R-22) |
| `contact` | `jsonb` | No | Structured contact data |
| `turnaround_days` | `integer` | No | Expected service time |
| `status` | `varchar(20)` | Yes | `active`, `inactive`, `blocked` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_provider_code (tenant_id, code)`; `uq_provider_tenant_id (tenant_id, id)` for composite FKs; `ck_provider_turnaround (turnaround_days IS NULL OR turnaround_days >= 0)`; `ck_provider_status`.
**Indexes:** primary key; `ix_provider_supplier (tenant_id, supplier_id)`; `ix_provider_code (tenant_id, code)`.
**Relationships:** N:1 optional supplier; 1:N prices; 1:N outsourced jobs.
**Business rules:** Resolves A-07 as R-22: this is a native provider record, not a supplier subtype and not an external platform connection. The optional supplier link is used for AP/payment through Procurement and Finance. Blocked providers cannot be selected on new outsourced jobs.
