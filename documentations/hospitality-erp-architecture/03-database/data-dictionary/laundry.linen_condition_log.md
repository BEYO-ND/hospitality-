# `laundry.linen_condition_log`

**Source:** `03-database/schema-definitions/laundry.md` (DB-10, ERD C10)
**Schema:** `laundry`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `linen_batch_id` | `uuid` | Yes | FK → `laundry.linen_batch.id` |
| `job_line_id` | `uuid` | No | FK → `laundry.job_line.id` |
| `from_code` | `varchar(30)` | Yes | FK → `laundry.linen_condition.code` |
| `to_code` | `varchar(30)` | Yes | FK → `laundry.linen_condition.code` |
| `quantity` | `numeric(18,4)` | Yes | Units affected |
| `reason` | `varchar(80)` | No | e.g. `collection`, `wash`, `damage_found`, `missing`, `recovered` |
| `changed_by` | `uuid` | Yes | FK → `identity.user.id` |
| `changed_at` | `timestamptz` | Yes | — |

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, linen_batch_id) → laundry.linen_batch(tenant_id, property_id, id)`; `(tenant_id, property_id, job_line_id) → laundry.job_line(tenant_id, property_id, id)`; `from_code`, `to_code → laundry.linen_condition(code)`; `changed_by → identity.user(id)`.
**Constraints:** `ck_condition_log_quantity (quantity > 0)`; `ck_condition_log_change (from_code <> to_code)`.
**Indexes:** primary key; `ix_condition_log_batch (tenant_id, linen_batch_id, changed_at DESC)`; `ix_condition_log_line (tenant_id, job_line_id)`; `ix_condition_log_transition (tenant_id, from_code, to_code)`.
**Relationships:** N:1 linen batch, optional job line, source/target condition, changing user.
**Business rules:** Append-only and immutable. A change is valid only if `laundry.linen_condition_transition` allows `from_code → to_code`; this table implements R-21. The linked linen batch's current `condition_code` and `quantity` are updated in the same transaction. `damaged`, `missing` and `discarded` transitions also create a `laundry.linen_exception`.
