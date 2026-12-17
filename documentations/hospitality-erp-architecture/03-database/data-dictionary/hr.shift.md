# `hr.shift`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `department_id` | `uuid` | No | FK → `property.department.id` |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(160)` | Yes | — |
| `start_time` | `time` | Yes | — |
| `end_time` | `time` | Yes | Earlier than `start_time` means overnight |
| `break_minutes` | `integer` | Yes | Default `0` |
| `grace_minutes` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, department_id) → property.department(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_shift_code (tenant_id, property_id, code)`; `uq_shift_tenant_id (tenant_id, id)` for composite FKs; `uq_shift_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_shift_time (start_time <> end_time)`; `ck_shift_minutes (break_minutes >= 0 AND grace_minutes >= 0)`; `ck_shift_status`. Application-enforced invariant: `department_id` requires `property_id`.
**Indexes:** primary key; `ix_shift_property (tenant_id, property_id)`; `ix_shift_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property/department; 1:N shift assignments and attendance records.
**Business rules:** Shift definitions are property-owned templates. No QR/RFID tag is stored; attendance is recorded by explicit date/time rows.
