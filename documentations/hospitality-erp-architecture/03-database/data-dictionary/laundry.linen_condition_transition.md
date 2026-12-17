# `laundry.linen_condition_transition`

**Source:** `03-database/schema-definitions/laundry.md` (DB-10, ERD C10)
**Schema:** `laundry`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `from_code` | `varchar(30)` | Yes | FK → `laundry.linen_condition.code` |
| `to_code` | `varchar(30)` | Yes | FK → `laundry.linen_condition.code` |
| `is_allowed` | `boolean` | Yes | Default `true` |
| `description` | `text` | No | — |

**Owner:** I Laundry · **Tenant-owned:** No · **PK:** `id uuid`
**FKs:** `from_code → laundry.linen_condition(code)`; `to_code → laundry.linen_condition(code)`.
**Constraints:** `uq_linen_condition_transition (from_code, to_code)`; `ck_linen_transition_not_self (from_code <> to_code)`.
**Indexes:** primary key; `ix_linen_transition_from (from_code, to_code)`.
**Relationships:** N:1 condition as source; N:1 condition as target.
**Business rules:** Allowed transitions are `clean → used|damaged`, `used → soiled|damaged|missing`, `soiled → clean|damaged|missing`, `damaged → discarded`, and `missing → clean` when recovered. The application checks this table before writing a condition log. Every non-allowed transition is rejected.
