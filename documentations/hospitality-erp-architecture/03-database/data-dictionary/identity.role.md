# `identity.role`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(60)` | Yes | Unique within tenant; stable |
| `name` | `varchar(120)` | Yes | — |
| `description` | `text` | No | — |
| `is_system` | `boolean` | Yes | Provisioned role code; default `false` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_role_code (tenant_id, code)`; `uq_role_tenant_id (tenant_id, id)`; `ck_role_status`.
**Indexes:** primary key; `ix_role_tenant (tenant_id, status)`; `ix_role_code (tenant_id, code)`.
**Relationships:** 1:N role permissions; 1:N membership roles; 1:N scoped role assignments (proposed); 1:N invitations with an initial role.
**Business rules:** Roles are tenant-local; a global role would imply cross-tenant access and is not used. `is_system = true` roles are created at tenant provisioning and have immutable codes. Platform administration remains in `platform.platform_admin`, not in tenant roles.
