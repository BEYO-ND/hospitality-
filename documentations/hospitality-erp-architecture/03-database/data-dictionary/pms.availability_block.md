# `pms.availability_block`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `accommodation_unit_id` | `uuid` | Yes | FK → `pms.accommodation_unit.id` |
| `start_date` | `date` | Yes | Inclusive |
| `end_date` | `date` | Yes | Exclusive |
| `reason` | `varchar(40)` | Yes | `maintenance`, `housekeeping`, `owner_use`, `other` |
| `status` | `varchar(20)` | Yes | `active`, `released` |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_availability_block (tenant_id, accommodation_unit_id, start_date, end_date, reason)`; `ck_availability_block_dates (end_date > start_date)`; `ck_availability_block_status`.
**Indexes:** primary key; `ix_availability_block_unit_dates (tenant_id, accommodation_unit_id, start_date, end_date)`; `ix_availability_block_property_dates (tenant_id, property_id, start_date, end_date)`.
**Relationships:** N:1 accommodation unit.
**Business rules:** Explicitly closes inventory; it is not a reservation and emits no billable usage event. Releasing a block sets `status = 'released'`; the row is not deleted. Open availability is derived: unit `active`, no active overlapping block, and no overlapping reservation in a status where `blocks_availability = true`.
