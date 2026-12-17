# `property.property_legal_entity`

**Source:** `03-database/schema-definitions/organization-property.md` (DB-02, ERD C02)
**Schema:** `property`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → property |
| `legal_entity_id` | `uuid` | Yes | FK → legal entity |
| `relationship_type` | `varchar(30)` | Yes | `owned`, `managed`, `franchised` |
| `is_primary` | `boolean` | Yes | Default `false` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | — |

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`.
**Constraints:** `ck_property_legal_dates`; `uq_property_legal_active (tenant_id, property_id, legal_entity_id, effective_from)`; partial unique `uq_property_legal_primary (tenant_id, property_id) WHERE is_primary = true AND effective_to IS NULL`.
**Indexes:** primary key; `ix_property_legal_property (tenant_id, property_id)`; `ix_property_legal_entity (tenant_id, legal_entity_id)`.
**Relationships:** N:1 property, N:1 legal entity.
**Business rules:** This is the **explicit property↔legal-entity relationship** required by BR-ORG-08. It drives which accounting book and consolidation group a property posts to. Mapping changes are effective-dated, never edited in place.
