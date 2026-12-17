# `organization.legal_entity`

**Source:** `03-database/schema-definitions/organization-property.md` (DB-02, ERD C02)
**Schema:** `organization`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `organization_id` | `uuid` | Yes | FK → organization |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `legal_name` | `varchar(200)` | Yes | — |
| `registration_number` | `varchar(80)` | No | — |
| `tax_id` | `varchar(80)` | No | Tax identifier, not a rate |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `address` | `jsonb` | No | Structured address |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** B Organization · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, organization_id)`, `created_by`.
**Constraints:** `uq_legal_entity_code (tenant_id, code)`; `uq_legal_entity_registration (tenant_id, registration_number)`; `uq_legal_entity_tenant_id (tenant_id, id)` for composite FKs; `ck_legal_entity_status`.
**Indexes:** primary key; `ix_legal_entity_org (tenant_id, organization_id)`.
**Relationships:** N:1 organization; 1:N property mappings; 1:N business registrations; 1:N accounting books (`finance.accounting_book`, DB-11).
**Business rules:** A legal entity is the accounting boundary. Amounts use the tenant currency (R-07); no separate currency column. Tax ID is data, not a hardcoded tax regime (R-09).
