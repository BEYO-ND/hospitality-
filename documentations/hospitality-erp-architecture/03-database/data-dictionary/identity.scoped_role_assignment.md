# `identity.scoped_role_assignment`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `membership_id` | `uuid` | Yes | FK → `identity.tenant_membership.id` |
| `role_id` | `uuid` | Yes | FK → `identity.role.id` |
| `property_id` | `uuid` | No | FK → `property.property.id`; required for department scope |
| `department_id` | `uuid` | No | FK → `property.department.id`; must belong to `property_id` |
| `status` | `varchar(20)` | Yes | `active`, `inactive`; default `active` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |
| `assigned_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, membership_id) → identity.tenant_membership(tenant_id, id)`; `(tenant_id, role_id) → identity.role(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `assigned_by → identity.user(id)`.
**Constraints:** `ck_scoped_role_target (property_id IS NOT NULL OR department_id IS NOT NULL)`; `ck_scoped_role_department (department_id IS NULL OR property_id IS NOT NULL)`; `ck_scoped_role_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_scoped_role_status`; partial unique `uq_scoped_role_active (tenant_id, membership_id, role_id, property_id, department_id) WHERE status = 'active' AND effective_to IS NULL`.
**Indexes:** primary key; `ix_scoped_role_membership (tenant_id, membership_id)`; `ix_scoped_role_property (tenant_id, property_id)`; `ix_scoped_role_department (tenant_id, property_id, department_id)`.
**Relationships:** N:1 membership; N:1 role; N:1 optional property; N:1 optional department.
**Business rules:** **Gated reserve only.** This table is not used for access decisions until R-12 is confirmed. If confirmed, a role assignment can be limited to one property or one department within that property; a department assignment always carries its property. A scoped grant is additive to tenant-wide grants from `tenant_membership_role`. A department in another property or tenant is rejected by the composite FK. Changes are effective-dated, never edited in place. If R-12 is rejected, this table is removed before C03 is finalized.
