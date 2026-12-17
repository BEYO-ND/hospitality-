# `pms.season`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `code` | `varchar(40)` | Yes | Unique within property and start year |
| `name` | `varchar(120)` | Yes | — |
| `start_date` | `date` | Yes | Inclusive |
| `end_date` | `date` | Yes | Inclusive |
| `priority` | `integer` | Yes | Default `0`; higher wins on overlap |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_season_code (tenant_id, property_id, code, EXTRACT(YEAR FROM start_date))` — expression unique index; `uq_season_tenant_id (tenant_id, id)`; `ck_season_dates (end_date >= start_date)`; `ck_season_status`.
**Indexes:** primary key; `ix_season_property_dates (tenant_id, property_id, start_date, end_date)`; `ix_season_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property; 1:N rates.
**Business rules:** Seasons are year-specific rows, not recurring templates in v1. A standard season row may be created per property/year to hold base rates. Overlapping seasons are allowed only with different priorities; the rate lookup chooses the highest-priority matching season.
