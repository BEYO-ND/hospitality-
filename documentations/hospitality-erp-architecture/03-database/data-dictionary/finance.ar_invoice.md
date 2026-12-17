# `finance.ar_invoice`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `folio_id` | `uuid` | No | FK → `guests.folio.id` |
| `customer_type` | `varchar(30)` | Yes | `guest`, `company`, `other` |
| `invoice_number` | `varchar(80)` | Yes | Unique within property |
| `invoice_date` | `date` | Yes | — |
| `due_date` | `date` | No | — |
| `total_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `balance_amount` | `numeric(18,4)` | Yes | Derived from payment allocations |
| `status` | `varchar(20)` | Yes | `open`, `partially_paid`, `paid`, `void` |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, folio_id) → guests.folio(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`.
**Constraints:** `uq_ar_invoice_number (tenant_id, property_id, invoice_number)`; `uq_ar_invoice_tenant_id (tenant_id, id)` for composite FKs; `ck_ar_invoice_dates (due_date IS NULL OR due_date >= invoice_date)`; `ck_ar_invoice_amounts (total_amount >= 0 AND balance_amount >= 0 AND balance_amount <= total_amount)`; `ck_ar_invoice_status`.
**Indexes:** primary key; `ix_ar_invoice_property (tenant_id, property_id, invoice_date)`; `ix_ar_invoice_folio (tenant_id, folio_id)`; `ix_ar_invoice_status (tenant_id, status)`.
**Relationships:** N:1 property/legal entity/book/optional folio/journal; 1:N payment allocations.
**Business rules:** May be created when a folio closes, through the approved PMS interface (BR-INT-03). No external invoicing platform or payment gateway is used. Applied taxes are snapshotted on the source folio lines.
