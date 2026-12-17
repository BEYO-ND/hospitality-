# `finance.cost_center`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | No | Null = tenant-wide cost centre |
| `department_id` | `uuid` | No | Null = not department-specific |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`.
**Constraints:** `uq_cost_center_code (tenant_id, code)`; `uq_cost_center_tenant_id (tenant_id, id)` for composite FKs; `ck_cost_center_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_cost_center_property (tenant_id, property_id)`; `ix_cost_center_code (tenant_id, code)`.
**Relationships:** N:1 optional property/department; 1:N journal lines and budgets.
**Business rules:** Cost centres support profitability reporting without creating reporting tables. A department-specific cost centre cannot reference a department in another property.
