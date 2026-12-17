# `restaurant.recipe`

**Source:** `03-database/schema-definitions/meal-packages-recipes.md` (DB-07, ERD C07)
**Schema:** `restaurant`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `outlet_id` | `uuid` | No | Null = property-wide recipe |
| `code` | `varchar(40)` | Yes | Unique within property |
| `name` | `varchar(160)` | Yes | — |
| `current_version_no` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `draft`, `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |
| `updated_by` | `uuid` | No | FK → `identity.user.id` |

**Owner:** E Restaurant and POS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, outlet_id) → restaurant.outlet(tenant_id, property_id, id)`; `created_by`, `updated_by → identity.user(id)`.
**Constraints:** `uq_recipe_code (tenant_id, property_id, code)`; `uq_recipe_tenant_id (tenant_id, id)`; `ck_recipe_status`.
**Indexes:** primary key; `ix_recipe_property (tenant_id, property_id)`; `ix_recipe_outlet (tenant_id, outlet_id)`; `ix_recipe_code (tenant_id, property_id, code)`.
**Relationships:** N:1 property, optional outlet; 1:N recipe versions.
**Business rules:** The master row holds stable identity and current status only. Ingredient/yield changes create an immutable `recipe_version`; the current master is not the historical authority. This follows the glossary definition of recipe version.
