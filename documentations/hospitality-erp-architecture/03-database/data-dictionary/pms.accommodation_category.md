# `pms.accommodation_category`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(120)` | Yes | e.g. `Deluxe Room`, `Pool Villa` |
| `category_type` | `varchar(30)` | Yes | `room`, `suite`, `villa`, `other` |
| `capacity_adults` | `integer` | Yes | Default `1`; must be ≥ 1 |
| `capacity_children` | `integer` | Yes | Default `0`; must be ≥ 0 |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_accommodation_category_code (tenant_id, property_id, code)`; `uq_category_tenant_id (tenant_id, id)`; `ck_category_capacity`; `ck_category_status`.
**Indexes:** primary key; `ix_category_property (tenant_id, property_id)`; `ix_category_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property; 1:N accommodation units; 1:N rates.
**Business rules:** This is the shared category used by rooms, villas and other bookable units (BR-PMS-01). A category never spans properties. Capacity is used for validation only; it does not override unit-level attributes.
