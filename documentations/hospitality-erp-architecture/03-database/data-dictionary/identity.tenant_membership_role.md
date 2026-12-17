# `identity.tenant_membership_role`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `membership_id` | `uuid` | Yes | FK → `identity.tenant_membership.id` |
| `role_id` | `uuid` | Yes | FK → `identity.role.id` |
| `status` | `varchar(20)` | Yes | `active`, `inactive`; default `active` |
| `assigned_by` | `uuid` | Yes | FK → `identity.user.id` |
| `assigned_at` | `timestamptz` | Yes | — |
| `revoked_at` | `timestamptz` | No | — |

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, membership_id) → identity.tenant_membership(tenant_id, id)`; `(tenant_id, role_id) → identity.role(tenant_id, id)`; `assigned_by → identity.user(id)`.
**Constraints:** `uq_membership_role (tenant_id, membership_id, role_id)`; `ck_membership_role_status`; `ck_membership_role_revocation (status = 'inactive' OR revoked_at IS NULL)`.
**Indexes:** primary key; `ix_membership_role_membership (tenant_id, membership_id)`; `ix_membership_role_role (tenant_id, role_id)`.
**Relationships:** N:1 membership; N:1 role.
**Business rules:** Confirmed baseline from R-10: a role assigned here applies tenant-wide across all properties and departments. A membership needs at least one active role to access the tenant. Multiple roles are unioned; conflicts are resolved by the most permissive grant because there are no deny rows. Revocation sets `status = 'inactive'` and `revoked_at`; the row is not deleted.
