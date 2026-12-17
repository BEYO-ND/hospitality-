# `pms.reservation_change`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `reservation_id` | `uuid` | Yes | FK → `pms.reservation.id` |
| `change_type` | `varchar(40)` | Yes | `created`, `status_changed`, `dates_changed`, `unit_changed`, `rate_changed`, `cancelled`, `guest_changed` |
| `from_values` | `jsonb` | No | Previous snapshot |
| `to_values` | `jsonb` | Yes | New snapshot |
| `old_status_code` | `varchar(30)` | No | FK → `pms.reservation_status.code` |
| `new_status_code` | `varchar(30)` | No | FK → `pms.reservation_status.code` |
| `reason` | `varchar(160)` | No | — |
| `correlation_id` | `uuid` | No | Same chain as reservation event |
| `changed_by` | `uuid` | Yes | FK → `identity.user.id` |
| `changed_at` | `timestamptz` | Yes | — |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, reservation_id) → pms.reservation(tenant_id, property_id, id)`; `old_status_code`, `new_status_code → pms.reservation_status(code)`; `changed_by → identity.user(id)`.
**Constraints:** `ck_reservation_change_type`. Application-enforced invariant: `change_type = 'status_changed'` requires both `old_status_code` and `new_status_code`.
**Indexes:** primary key; `ix_reservation_change_reservation (tenant_id, reservation_id, changed_at DESC)`; `ix_reservation_change_property (tenant_id, property_id, change_type, changed_at)`.
**Relationships:** N:1 reservation; N:1 optional old/new status.
**Business rules:** Append-only audit of reservation changes and cancellations (BR-PMS-04). A status change is valid only if `pms.reservation_status_transition.is_allowed = true`. Every write here is correlated with the outbox event that carries `reservation.confirmed` or other lifecycle events.
