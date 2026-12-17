# `organization.business_registration`

**Source:** `03-database/schema-definitions/organization-property.md` (DB-02, ERD C02)
**Schema:** `organization`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `legal_entity_id` | `uuid` | Yes | FK → legal entity |
| `registration_type` | `varchar(40)` | Yes | e.g. `company_registration`, `tax_registration`, `license` |
| `registration_number` | `varchar(80)` | Yes | — |
| `issuing_authority` | `varchar(160)` | No | — |
| `issued_at` | `date` | No | — |
| `expires_at` | `date` | No | — |
| `document_reference` | `varchar(255)` | No | Object-storage key, not a URL |

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`.
**Constraints:** `ck_registration_dates (expires_at IS NULL OR issued_at IS NULL OR expires_at >= issued_at)`; `uq_registration (tenant_id, legal_entity_id, registration_type, registration_number)`.
**Indexes:** primary key; `ix_registration_entity (tenant_id, legal_entity_id)`; `ix_registration_expiry (tenant_id, expires_at)`.
**Relationships:** N:1 legal entity.
**Business rules:** Multiple registrations per legal entity are allowed. Expiry is tracked here; no country-specific validation rules are hardcoded (R-09).
