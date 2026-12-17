# `operations.room_inspection_item`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `room_inspection_id` | `uuid` | Yes | FK → `operations.room_inspection.id` |
| `line_no` | `integer` | Yes | — |
| `item_name` | `varchar(160)` | Yes | e.g. `linen`, `floor`, `bathroom` |
| `result` | `varchar(20)` | Yes | `pass`, `fail`, `not_applicable` |
| `notes` | `text` | No | — |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** K Housekeeping · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, room_inspection_id) → operations.room_inspection(tenant_id, id)`.
**Constraints:** `uq_room_inspection_item (tenant_id, room_inspection_id, line_no)`; `ck_inspection_item_result`.
**Indexes:** primary key; `ix_inspection_item_inspection (tenant_id, room_inspection_id, line_no)`.
**Relationships:** N:1 inspection.
**Business rules:** Item names are free-text checklist entries captured with the inspection; no separate template table is required in v1. Rows are immutable once the inspection is completed.
