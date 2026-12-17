# `pms.reservation_status`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `code` | `varchar(30)` | Yes | `tentative`, `confirmed`, `checked_in`, `checked_out`, `cancelled`, `no_show` |
| `name` | `varchar(80)` | Yes | — |
| `blocks_availability` | `boolean` | Yes | R-13: true only for `confirmed` and `checked_in` |
| `is_terminal` | `boolean` | Yes | true for `checked_out`, `cancelled`, `no_show` |
| `sort_order` | `integer` | Yes | — |

**Owner:** D PMS · **Tenant-owned:** No · **PK:** `code varchar(30)`
**FKs:** none.
**Constraints:** primary key `code`; `ck_reservation_status_flags ((code IN ('confirmed','checked_in')) = blocks_availability)`.
**Indexes:** primary key.
**Relationships:** 1:N reservations; 1:N transitions as `from_code`; 1:N transitions as `to_code`.
**Business rules:** This lookup encodes R-13. `tentative` holds do not block availability and may expire; expiry is recorded as a cancellation with reason `tentative_expired`, not a seventh status.
