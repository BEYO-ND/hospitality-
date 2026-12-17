# `operations.asset_condition_log`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `asset_id` | `uuid` | Yes | FK → `operations.maintenance_asset.id` |
| `from_code` | `varchar(30)` | Yes | FK → `operations.asset_condition.code` |
| `to_code` | `varchar(30)` | Yes | FK → `operations.asset_condition.code` |
| `reason` | `varchar(120)` | No | — |
| `occurred_at` | `timestamptz` | Yes | — |
| `changed_by` | `uuid` | Yes | FK → `identity.user.id` |
| `correlation_id` | `uuid` | No | — |

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, asset_id) → operations.maintenance_asset(tenant_id, property_id, id)`; `from_code`, `to_code → operations.asset_condition(code)`; `changed_by → identity.user(id)`.
**Constraints:** `ck_asset_condition_log_change (from_code <> to_code)`.
**Indexes:** primary key; `ix_asset_condition_log_asset (tenant_id, asset_id, occurred_at DESC)`; `ix_asset_condition_log_property (tenant_id, property_id, occurred_at DESC)`.
**Relationships:** N:1 asset, source/target condition, changing user.
**Business rules:** Append-only and immutable. The asset's current `condition_code` is updated in the same transaction. `out_of_service` creates a maintenance request and may request a PMS availability block through the interface, never by direct PMS write.
