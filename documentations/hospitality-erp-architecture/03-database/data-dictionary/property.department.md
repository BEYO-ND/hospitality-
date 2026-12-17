# `property.department`

**Source:** `03-database/schema-definitions/organization-property.md` (DB-02, ERD C02)
**Schema:** `property`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → property |
| `parent_department_id` | `uuid` | No | Must belong to same property |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(120)` | Yes | — |
| `department_type` | `varchar(40)` | Yes | `front_office`, `housekeeping`, `restaurant`, `laundry`, `maintenance`, `hr`, `finance`, `other` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, parent_department_id) → property.department(tenant_id, property_id, id)`.
**Constraints:** `uq_department_code (tenant_id, property_id, code)`; `uq_department_scope_id (tenant_id, property_id, id)`; `ck_department_no_self_parent`.
**Indexes:** primary key; `ix_department_property (tenant_id, property_id)`; `ix_department_parent (tenant_id, property_id, parent_department_id)`.
**Relationships:** self-referencing 1:N within a property; N:1 property; 1:N role scopes (C03); 1:N housekeeping/maintenance tasks (C13).
**Business rules:** A child department cannot reference a parent in another property. Department is the finest authorization scope proposed in R-12.
