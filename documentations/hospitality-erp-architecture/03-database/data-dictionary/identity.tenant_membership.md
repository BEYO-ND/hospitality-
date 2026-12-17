# `identity.tenant_membership`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | FK → `tenancy.tenant.id` |
| `user_id` | `uuid` | Yes | FK → `identity.user.id` (global user, R-10) |
| `status` | `varchar(20)` | Yes | `invited`, `active`, `suspended`, `removed` |
| `joined_at` | `timestamptz` | No | — |
| `invited_by` | `uuid` | No | FK → `identity.user.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** C User Management and Security · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `user_id`, `invited_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_membership (tenant_id, user_id)`; `uq_membership_tenant_id (tenant_id, id)`; `uq_membership_scope_id (tenant_id, id, user_id)` for composite FKs; `ck_membership_status`.
**Indexes:** primary key; `ix_membership_user (user_id)`; `ix_membership_tenant_status (tenant_id, status)`.
**Relationships:** N:1 tenant; N:1 global user; 1:N sessions; 1:N tenant-wide role assignments; 1:N scoped assignments (proposed); 1:N invitations accepted into this membership.
**Business rules:** R-10 confirmed: one global user may belong to many tenants, with roles and scope carried per membership. A removed or suspended membership denies access immediately. Memberships are never deleted; status changes are audited. RLS uses `tenant_id`, which is server-derived from the verified membership, not from the request body.
