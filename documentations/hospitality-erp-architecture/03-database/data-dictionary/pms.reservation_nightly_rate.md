# `pms.reservation_nightly_rate`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `reservation_id` | `uuid` | Yes | FK → `pms.reservation.id` |
| `stay_date` | `date` | Yes | One row per night |
| `base_amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `discount_amount` | `numeric(18,4)` | Yes | Default `0` |
| `tax_rate` | `numeric(12,6)` | Yes | Snapshot |
| `tax_amount` | `numeric(18,4)` | Yes | Default `0` |
| `total_amount` | `numeric(18,4)` | Yes | Derived at write time |
| `tax_code_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.tax_code.id` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, reservation_id) → pms.reservation(tenant_id, property_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_reservation_nightly_rate (tenant_id, reservation_id, stay_date)`; `ck_nightly_rate_amounts (base_amount >= 0 AND discount_amount >= 0 AND tax_amount >= 0 AND total_amount >= 0)`.
**Indexes:** primary key; `ix_nightly_rate_reservation (tenant_id, reservation_id, stay_date)`; `ix_nightly_rate_date (tenant_id, property_id, stay_date)`.
**Relationships:** N:1 reservation.
**Business rules:** Immutable once written. This preserves the seasonal/rate-plan decision for every night (BR-PMS-03) and supports occupancy/revenue reporting without recomputing historical rates. Sum of `total_amount` must equal `pms.reservation.total_amount`; enforced by application on write.
