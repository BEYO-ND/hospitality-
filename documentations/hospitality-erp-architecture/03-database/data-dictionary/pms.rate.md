# `pms.rate`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `rate_plan_version_id` | `uuid` | Yes | FK → `pms.rate_plan_version.id` |
| `accommodation_category_id` | `uuid` | Yes | FK → `pms.accommodation_category.id` |
| `season_id` | `uuid` | No | Null = version-wide base rate |
| `amount` | `numeric(18,4)` | Yes | Tenant currency (R-07) |
| `min_stay_nights` | `integer` | Yes | Default `1` |
| `max_stay_nights` | `integer` | No | Null = no maximum |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, rate_plan_version_id) → pms.rate_plan_version(tenant_id, property_id, id)`; `(tenant_id, accommodation_category_id) → pms.accommodation_category(tenant_id, id)`; `(tenant_id, season_id) → pms.season(tenant_id, id)`.
**Constraints:** `uq_rate_scope` expression unique index on `(tenant_id, rate_plan_version_id, accommodation_category_id, COALESCE(season_id, '00000000-0000-0000-0000-000000000000'::uuid), min_stay_nights, COALESCE(max_stay_nights, 0))`; `ck_rate_amount (amount >= 0)`; `ck_rate_stay_nights (max_stay_nights IS NULL OR max_stay_nights >= min_stay_nights)`.
**Indexes:** primary key; `ix_rate_version (tenant_id, rate_plan_version_id)`; `ix_rate_category (tenant_id, accommodation_category_id)`; `ix_rate_season (tenant_id, season_id)`.
**Relationships:** N:1 rate-plan version; N:1 accommodation category; N:1 optional season.
**Business rules:** Amounts are always in the tenant currency; no FX table or per-row currency (R-07). Rates are immutable with their version. Rate lookup order is: exact season + stay-length match, then season base, then version-wide base. No tax is embedded in a rate; tax is snapshotted on the reservation line (R-09).
