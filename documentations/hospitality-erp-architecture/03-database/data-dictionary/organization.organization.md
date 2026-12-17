# `organization.organization`

**Source:** `03-database/schema-definitions/organization-property.md` (DB-02, ERD C02)
**Schema:** `organization`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `parent_organization_id` | `uuid` | No | Null for a root/group organization |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `organization_type` | `varchar(30)` | Yes | `group`, `company`, `operating` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, parent_organization_id) → organization.organization(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_organization_code (tenant_id, code)`; `uq_organization_tenant_id (tenant_id, id)` for composite FK support; `ck_organization_no_self_parent (parent_organization_id <> id)`; `ck_organization_type`.
**Indexes:** primary key; `ix_organization_parent (tenant_id, parent_organization_id)`; `ix_organization_code (tenant_id, code)`.
**Relationships:** self-referencing 1:N parent-child; 1:N legal entities; 1:N properties; 1:N settings.
**Business rules:** Parent-child cycles are rejected by application logic. Group reports aggregate child organizations. An organization never spans tenants.
