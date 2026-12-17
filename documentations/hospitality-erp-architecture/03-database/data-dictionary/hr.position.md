# `hr.position`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | e.g. `front_desk_agent`, `chef_de_partie` |
| `grade` | `varchar(60)` | No | Tenant-defined job grade |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_position_code (tenant_id, code)`; `uq_position_tenant_id (tenant_id, id)` for composite FKs; `ck_position_status`.
**Indexes:** primary key; `ix_position_code (tenant_id, code)`.
**Relationships:** 1:N contracts and assignments.
**Business rules:** Tenant-defined job catalogue. No country-specific job classification is seeded.
