# `pms.rate_plan_version`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `rate_plan_id` | `uuid` | Yes | FK → `pms.rate_plan.id` |
| `version_no` | `integer` | Yes | Starts at 1 per rate plan |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `draft`, `active`, `expired` |
| `cancellation_policy` | `jsonb` | No | Typed rule snapshot, no external policy service |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, rate_plan_id) → pms.rate_plan(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_rate_plan_version (tenant_id, rate_plan_id, version_no)`; `uq_rate_plan_version_tenant_id (tenant_id, id)`; `ck_rate_plan_version_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_rate_plan_version_status`.
**Indexes:** primary key; `ix_rate_plan_version_plan (tenant_id, rate_plan_id)`; `ix_rate_plan_version_effective (tenant_id, property_id, effective_from, effective_to)`.
**Relationships:** N:1 rate plan; 1:N rates; 1:N reservations.
**Business rules:** An `active` or `expired` version is immutable; only `draft` versions may be edited. Overlapping active versions of the same rate plan are rejected. Reservations link to the exact version used at booking time, so later price changes never rewrite history (BR-PMS-03).
