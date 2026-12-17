# `operations.asset_condition`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `code` | `varchar(30)` | Yes | `good`, `fair`, `poor`, `out_of_service` |
| `name` | `varchar(80)` | Yes | — |
| `is_operational` | `boolean` | Yes | False only for `out_of_service` |
| `sort_order` | `integer` | Yes | — |

**Owner:** L Maintenance · **Tenant-owned:** No · **PK:** `code varchar(30)`
**FKs:** none.
**Constraints:** primary key `code`; `ck_asset_condition_operational ((code <> 'out_of_service') = is_operational)`.
**Indexes:** primary key.
**Relationships:** 1:N maintenance assets; 1:N condition logs as source and target.
**Business rules:** Condition is recorded by explicit state and append-only logs, not by QR/RFID tag. `out_of_service` requires a maintenance request and may trigger a PMS availability block through the interface.
