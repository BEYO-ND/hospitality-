# `pms.rate_plan`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(120)` | Yes | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `description` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_rate_plan_code (tenant_id, property_id, code)`; `uq_rate_plan_tenant_id (tenant_id, id)`; `ck_rate_plan_status`.
**Indexes:** primary key; `ix_rate_plan_property (tenant_id, property_id)`; `ix_rate_plan_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property; 1:N rate-plan versions.
**Business rules:** A rate plan is a stable container; pricing changes create a new immutable version, never an in-place edit. Deactivating a plan does not rewrite existing reservations.
