# `laundry.linen_condition`

**Source:** `03-database/schema-definitions/laundry.md` (DB-10, ERD C10)
**Schema:** `laundry`

| Column | Type | Required | Notes |
|---|---|---|---|
| `code` | `varchar(30)` | Yes | `clean`, `used`, `soiled`, `damaged`, `missing`, `discarded` |
| `name` | `varchar(80)` | Yes | — |
| `is_terminal` | `boolean` | Yes | true only for `discarded` |
| `sort_order` | `integer` | Yes | — |

**Owner:** I Laundry · **Tenant-owned:** No · **PK:** `code varchar(30)`
**FKs:** none.
**Constraints:** primary key `code`; `ck_linen_condition_terminal ((code = 'discarded') = is_terminal)`.
**Indexes:** primary key.
**Relationships:** 1:N linen batches; 1:N job lines; 1:N condition logs as source and target.
**Business rules:** This lookup encodes R-21. Condition is recorded by explicit state, not by QR/RFID scan. `discarded` is terminal; a replacement is a new linen batch, not a reuse of the discarded one.
