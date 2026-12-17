# `identity.role_permission`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `role_id` | `uuid` | Yes | FK → `identity.role.id` |
| `permission_id` | `uuid` | Yes | FK → `identity.permission.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, role_id) → identity.role(tenant_id, id)`; `permission_id → identity.permission(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_role_permission (tenant_id, role_id, permission_id)`.
**Indexes:** primary key; `ix_role_permission_role (tenant_id, role_id)`; `ix_role_permission_permission (tenant_id, permission_id)`.
**Relationships:** N:1 role; N:1 global permission.
**Business rules:** Authorization is deny-by-default and additive: a grant adds a permission, and there are no explicit deny rows in v1. Permission changes take effect on the next authorization cache refresh and are audited.
