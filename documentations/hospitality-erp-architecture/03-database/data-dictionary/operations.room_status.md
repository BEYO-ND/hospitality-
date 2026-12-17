# `operations.room_status`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `accommodation_unit_id` | `uuid` | Yes | FK → `pms.accommodation_unit.id` |
| `status_code` | `varchar(30)` | Yes | FK → `operations.housekeeping_status.code` |
| `status_changed_at` | `timestamptz` | Yes | — |
| `source` | `varchar(30)` | Yes | `housekeeping`, `pms`, `maintenance`, `manual` |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `status_code → operations.housekeeping_status(code)`; `created_by → identity.user(id)`.
**Constraints:** `uq_room_status (tenant_id, property_id, accommodation_unit_id)`; `uq_room_status_tenant_id (tenant_id, id)` for composite FKs; `ck_room_status_source`.
**Indexes:** primary key; `ix_room_status_property (tenant_id, property_id, status_code)`; `ix_room_status_unit (tenant_id, accommodation_unit_id)`.
**Relationships:** N:1 property, accommodation unit, status; 1:N status logs.
**Business rules:** Exactly one current housekeeping-state row exists per PMS accommodation unit. This is the authoritative room status; PMS does not duplicate it on `pms.accommodation_unit`. Every change appends `operations.room_status_log` and emits an idempotent room-status event to PMS through the outbox.
