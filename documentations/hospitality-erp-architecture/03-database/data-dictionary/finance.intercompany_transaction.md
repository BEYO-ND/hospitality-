# `finance.intercompany_transaction`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `from_legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `to_legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `property_id` | `uuid` | No | FK → `property.property.id` |
| `transaction_date` | `date` | Yes | — |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `description` | `text` | No | — |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `eliminated` |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, from_legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, to_legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`.
**Constraints:** `uq_intercompany_transaction_tenant_id (tenant_id, id)` for composite FKs; `ck_intercompany_entities (from_legal_entity_id <> to_legal_entity_id)`; `ck_intercompany_amount (amount > 0)`; `ck_intercompany_status`.
**Indexes:** primary key; `ix_intercompany_from (tenant_id, from_legal_entity_id, transaction_date)`; `ix_intercompany_to (tenant_id, to_legal_entity_id, transaction_date)`.
**Relationships:** N:1 legal entities, optional property/journal; 1:N eliminations.
**Business rules:** Implements BR-ACC-02. Each side posts in its own book; group reporting eliminates the pair through `finance.elimination_entry`. No cross-tenant transaction is representable.
