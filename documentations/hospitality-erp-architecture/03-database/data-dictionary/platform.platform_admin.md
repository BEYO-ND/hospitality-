# `platform.platform_admin`

**Source:** `03-database/schema-definitions/platform-tenancy.md` (DB-01, ERD C01)
**Schema:** `platform`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `user_id` | `uuid` | Yes | FK → `identity.user.id` (global user, R-10) |
| `status` | `varchar(20)` | Yes | `active`, `suspended` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** A Platform and SaaS · **Tenant-owned:** No · **PK:** `id uuid`
**FKs:** user_id, created_by → `identity.user.id`.
**Constraints:** `uq_platform_admin_user (user_id)`; `ck_platform_admin_status`.
**Indexes:** primary key.
**Relationships:** N:1 global user.
**Business rules:** Platform administration is a separate role, not a tenant membership. All platform-admin actions write to `audit.platform_audit_log`, never by disabling RLS.
