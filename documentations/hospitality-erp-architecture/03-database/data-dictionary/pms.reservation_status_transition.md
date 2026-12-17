# `pms.reservation_status_transition`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `from_code` | `varchar(30)` | Yes | FK → `pms.reservation_status.code` |
| `to_code` | `varchar(30)` | Yes | FK → `pms.reservation_status.code` |
| `is_allowed` | `boolean` | Yes | Default `true` |
| `description` | `text` | No | — |

**Owner:** D PMS · **Tenant-owned:** No · **PK:** `id uuid`
**FKs:** `from_code → pms.reservation_status(code)`; `to_code → pms.reservation_status(code)`.
**Constraints:** `uq_status_transition (from_code, to_code)`; `ck_status_transition_not_self (from_code <> to_code)`.
**Indexes:** primary key; `ix_status_transition_from (from_code, to_code)`.
**Relationships:** N:1 status as source; N:1 status as target.
**Business rules:** Allowed transitions are `tentative → confirmed|cancelled|no_show`, `confirmed → checked_in|cancelled|no_show`, and `checked_in → checked_out`. Terminal statuses have no outgoing allowed transition. The application checks this table before changing status.
