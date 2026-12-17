# `operations.housekeeping_status`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `code` | `varchar(30)` | Yes | `clean`, `dirty`, `in_progress`, `inspected`, `out_of_order` |
| `name` | `varchar(80)` | Yes | — |
| `is_available` | `boolean` | Yes | True only for `clean` and `inspected` |
| `sort_order` | `integer` | Yes | — |

**Owner:** K Housekeeping · **Tenant-owned:** No · **PK:** `code varchar(30)`
**FKs:** none.
**Constraints:** primary key `code`; `ck_housekeeping_status_availability ((code IN ('clean','inspected')) = is_available)`.
**Indexes:** primary key.
**Relationships:** 1:N room statuses; 1:N status logs as source and target.
**Business rules:** This lookup defines the C13 room-state vocabulary. It is not a reservation status; PMS continues to own booking lifecycle. `out_of_order`, `dirty` and `in_progress` are not available for new occupancy. No QR/RFID scan writes this table.
