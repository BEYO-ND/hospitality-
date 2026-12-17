# `finance.payment`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `payment_type` | `varchar(20)` | Yes | `ap`, `ar`, `deposit`, `refund` |
| `direction` | `varchar(20)` | Yes | `inbound`, `outbound` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `bank_account_id` | `uuid` | No | FK → `finance.bank_account.id` |
| `supplier_id` | `uuid` | No | FK → `procurement.supplier.id` |
| `folio_payment_id` | `uuid` | No | FK → `guests.folio_payment.id` |
| `accounting_book_id` | `uuid` | No | FK → `finance.accounting_book.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `paid_at` | `timestamptz` | Yes | — |
| `reference` | `varchar(120)` | No | Internal/payment reference; no card data |
| `status` | `varchar(20)` | Yes | `draft`, `approved`, `posted`, `void` |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id` |
| `source_module` | `varchar(40)` | Yes | `procurement`, `guests`, `finance`, `other` |
| `source_id` | `uuid` | No | Request id in owning module |
| `idempotency_key` | `varchar(120)` | Yes | Unique per source module |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, bank_account_id) → finance.bank_account(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, folio_payment_id) → guests.folio_payment(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_payment_idempotency (tenant_id, source_module, idempotency_key)`; `uq_payment_tenant_id (tenant_id, id)` for composite FKs; `ck_payment_amount (amount > 0)`; `ck_payment_direction ((payment_type IN ('ap','refund') AND direction = 'outbound') OR (payment_type IN ('ar','deposit') AND direction = 'inbound'))`; `ck_payment_post (status <> 'posted' OR journal_entry_id IS NOT NULL)`; `ck_payment_status`.
**Indexes:** primary key; `ix_payment_entity (tenant_id, legal_entity_id, paid_at DESC)`; `ix_payment_supplier (tenant_id, supplier_id)`; `ix_payment_source (tenant_id, source_module, source_id)`.
**Relationships:** N:1 legal entity, optional bank/supplier/folio payment/book/journal; 1:N allocations.
**Business rules:** Resolves `procurement.supplier_payment_request.finance_payment_id`. Finance alone executes payments; no external payment gateway or bank API is integrated. Posted payments are immutable; void/reversal uses a new journal entry.
