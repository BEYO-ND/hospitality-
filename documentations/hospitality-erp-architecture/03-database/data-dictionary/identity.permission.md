# `identity.permission`

**Source:** `03-database/schema-definitions/identity-access.md` (DB-03, ERD C03)
**Schema:** `identity`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `code` | `varchar(120)` | Yes | Stable technical code, e.g. `pms.reservation.create` |
| `module_code` | `varchar(40)` | Yes | FK → `platform.module.code` |
| `description` | `text` | No | — |

**Owner:** C User Management and Security · **Tenant-owned:** No — global catalog · **PK:** `id uuid`
**FKs:** `module_code → platform.module(code)` (global-to-global; no tenant column). **Pending R-23:** the FK is not created until the module-code taxonomy is decided.
**Constraints:** `uq_permission_code (code)`.
**Indexes:** primary key; `ix_permission_module (module_code)`.
**Relationships:** 1:N role permissions.
**Business rules:** Permissions describe actions only; data scope is resolved separately. Permission codes are stable because audit logs and API policies reference them. No tenant-specific or jurisdiction-specific permissions are seeded.
