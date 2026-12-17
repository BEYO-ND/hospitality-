# `finance.ap_invoice`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `supplier_id` | `uuid` | Yes | FK → `procurement.supplier.id` |
| `invoice_number` | `varchar(80)` | Yes | Supplier's number |
| `invoice_date` | `date` | Yes | — |
| `due_date` | `date` | No | — |
| `total_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `balance_amount` | `numeric(18,4)` | Yes | Derived from payment allocations |
| `status` | `varchar(20)` | Yes | `open`, `partially_paid`, `paid`, `void` |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_ap_invoice_number (tenant_id, supplier_id, invoice_number)`; `uq_ap_invoice_tenant_id (tenant_id, id)` for composite FKs; `ck_ap_invoice_dates (due_date IS NULL OR due_date >= invoice_date)`; `ck_ap_invoice_amounts (total_amount >= 0 AND balance_amount >= 0 AND balance_amount <= total_amount)`; `ck_ap_invoice_status`.
**Indexes:** primary key; `ix_ap_invoice_supplier (tenant_id, supplier_id)`; `ix_ap_invoice_book (tenant_id, accounting_book_id, invoice_date)`; `ix_ap_invoice_status (tenant_id, status)`.
**Relationships:** N:1 property/legal entity/book/supplier/journal; 1:N payment allocations.
**Business rules:** Resolves `procurement.supplier_invoice.finance_ap_invoice_id`. Created from an approved Procurement interface; AP journal is posted here only. Payment allocations reduce `balance_amount`; void requires an unposted invoice or a reversal.
