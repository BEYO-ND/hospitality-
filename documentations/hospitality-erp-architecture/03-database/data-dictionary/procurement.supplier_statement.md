# `procurement.supplier_statement`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `statement_number` | `varchar(80)` | Yes | Supplier's statement reference |
| `period_start` | `date` | Yes | — |
| `period_end` | `date` | Yes | — |
| `statement_date` | `date` | Yes | — |
| `total_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `status` | `varchar(20)` | Yes | `received`, `reconciled`, `disputed` |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_supplier_statement (tenant_id, property_id, supplier_id, statement_number)`; `ck_statement_period (period_end >= period_start AND statement_date >= period_end)`; `ck_statement_amount (total_amount >= 0)`; `ck_statement_status`.
**Indexes:** primary key; `ix_statement_supplier (tenant_id, supplier_id)`; `ix_statement_period (tenant_id, period_start, period_end)`.
**Relationships:** N:1 property, legal entity, supplier.
**Business rules:** Statements are reconciliation inputs, not accounting postings. Application logic compares the statement to invoices and payment requests for the same supplier, property and legal entity. No supplier portal or external EDI integration is introduced.
