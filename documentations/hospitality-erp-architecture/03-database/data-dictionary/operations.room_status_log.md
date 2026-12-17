# `operations.room_status_log`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `accommodation_unit_id` | `uuid` | Yes | FK → `pms.accommodation_unit.id` |
| `room_status_id` | `uuid` | Yes | FK → `operations.room_status.id` |
| `from_code` | `varchar(30)` | Yes | FK → `operations.housekeeping_status.code` |
| `to_code` | `varchar(30)` | Yes | FK → `operations.housekeeping_status.code` |
| `reason` | `varchar(120)` | No | e.g. `checkout`, `cleaning_completed`, `inspection_failed` |
| `occurred_at` | `timestamptz` | Yes | — |
| `changed_by` | `uuid` | Yes | FK → `identity.user.id` |
| `correlation_id` | `uuid` | No | Links to the outbox event |

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, room_status_id) → operations.room_status(tenant_id, id)`; `from_code`, `to_code → operations.housekeeping_status(code)`; `changed_by → identity.user(id)`.
**Constraints:** `ck_room_status_log_change (from_code <> to_code)`.
**Indexes:** primary key; `ix_room_status_log_unit (tenant_id, accommodation_unit_id, occurred_at DESC)`; `ix_room_status_log_status (tenant_id, room_status_id, occurred_at DESC)`.
**Relationships:** N:1 accommodation unit, room status, source/target status, changing user.
**Business rules:** Append-only and immutable. The current `room_status` row is updated in the same transaction. The `correlation_id` ties each state change to the room-status event consumed by PMS.
