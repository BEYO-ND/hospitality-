# `pms.accommodation_unit`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `accommodation_category_id` | `uuid` | Yes | FK → `pms.accommodation_category.id` |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(120)` | No | Optional display label |
| `status` | `varchar(20)` | Yes | `active`, `inactive`; housekeeping state lives in C13 |
| `floor` | `varchar(20)` | No | — |
| `area_sqm` | `numeric(12,2)` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, accommodation_category_id) → pms.accommodation_category(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_accommodation_unit_code (tenant_id, property_id, code)`; `uq_unit_tenant_id (tenant_id, id)`; `uq_unit_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_unit_status`.
**Indexes:** primary key; `ix_unit_property (tenant_id, property_id)`; `ix_unit_category (tenant_id, accommodation_category_id)`; `ix_unit_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property; N:1 category; 1:N unit attributes; 1:N availability blocks; 1:N reservations.
**Business rules:** One row per physical bookable unit. Inactive units cannot be reserved. Region and currency are inherited from the tenant (R-15, R-07); no per-unit currency column.
