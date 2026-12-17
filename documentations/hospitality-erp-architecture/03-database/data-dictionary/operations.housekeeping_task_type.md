# `operations.housekeeping_task_type`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | e.g. `checkout_clean`, `stay_over_clean`, `deep_clean` |
| `default_duration_minutes` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_housekeeping_task_type_code (tenant_id, code)`; `uq_housekeeping_task_type_tenant_id (tenant_id, id)` for composite FKs; `ck_task_type_duration (default_duration_minutes >= 0)`; `ck_housekeeping_task_type_status`.
**Indexes:** primary key; `ix_housekeeping_task_type_code (tenant_id, code)`.
**Relationships:** 1:N schedules and tasks.
**Business rules:** Tenant-defined task catalogue. No QR/RFID instruction tag is stored.
