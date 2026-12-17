# `pms.accommodation_unit_attribute`

**Source:** `03-database/schema-definitions/pms.md` (DB-04, ERD C04)
**Schema:** `pms`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `accommodation_unit_id` | `uuid` | Yes | FK → `pms.accommodation_unit.id` |
| `key` | `varchar(80)` | Yes | e.g. `bed_type`, `view`, `villa_features` |
| `value` | `jsonb` | Yes | Typed value validated by application |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`.
**Constraints:** `uq_unit_attribute (tenant_id, accommodation_unit_id, key)`.
**Indexes:** primary key; `ix_unit_attribute_unit (tenant_id, accommodation_unit_id)`; GIN index on `value` for JSON queries.
**Relationships:** N:1 accommodation unit.
**Business rules:** This is the specialization mechanism for rooms, villas and other unit types (BR-PMS-01). No monetary value is stored as untyped JSON. Keys are tenant-defined, but a documented key catalog should be maintained in the data dictionary before implementation.
