# `procurement.supplier`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(200)` | Yes | Trading name |
| `legal_name` | `varchar(200)` | No | — |
| `supplier_type` | `varchar(30)` | Yes | `goods`, `services`, `both` |
| `tax_id` | `varchar(80)` | No | Data, not a tax-rate rule (R-09) |
| `payment_term_days` | `integer` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `active`, `inactive`, `blocked` |
| `address` | `jsonb` | No | Structured address |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_supplier_code (tenant_id, code)`; `uq_supplier_tenant_id (tenant_id, id)` for composite FKs; `ck_supplier_type`; `ck_supplier_status`; `ck_payment_term_days (payment_term_days >= 0)`.
**Indexes:** primary key; `ix_supplier_code (tenant_id, code)`; `ix_supplier_status (tenant_id, status)`.
**Relationships:** 1:N contacts, requests, orders, receipts, invoices, returns, statements and payment requests; 1:N `inventory.batch` (DB-08).
**Business rules:** Resolves the DB-08 `inventory.batch.supplier_id` FK. Suppliers are tenant-wide masters; property and legal-entity context belong on transaction documents. Blocked suppliers cannot be selected on new requests or orders. No currency column is stored (R-07).
