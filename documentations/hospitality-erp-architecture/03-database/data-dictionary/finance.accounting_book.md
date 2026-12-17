# `finance.accounting_book`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id`; accounting boundary |
| `code` | `varchar(40)` | Yes | Unique within legal entity |
| `name` | `varchar(160)` | Yes | — |
| `book_type` | `varchar(30)` | Yes | `operational`, `consolidation`, `intercompany` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_accounting_book_code (tenant_id, legal_entity_id, code)`; `uq_accounting_book_tenant_id (tenant_id, id)` for composite FKs; `ck_accounting_book_type`; `ck_accounting_book_status`.
**Indexes:** primary key; `ix_accounting_book_entity (tenant_id, legal_entity_id)`; `ix_accounting_book_code (tenant_id, legal_entity_id, code)`.
**Relationships:** N:1 legal entity; 1:N periods, journals, invoices, budgets and assets.
**Business rules:** Resolves `guests.folio.accounting_book_id`. A book belongs to exactly one legal entity; a property posts to the book of its active legal-entity mapping (DB-02). Consolidation and intercompany books are separate from operational books.
