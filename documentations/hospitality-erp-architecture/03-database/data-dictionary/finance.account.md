# `finance.account`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `parent_account_id` | `uuid` | No | Null for a top-level account |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `account_type` | `varchar(30)` | Yes | `asset`, `liability`, `equity`, `revenue`, `expense` |
| `is_control` | `boolean` | Yes | Default `false` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, parent_account_id) → finance.account(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_account_code (tenant_id, code)`; `uq_account_tenant_id (tenant_id, id)` for composite FKs; `ck_account_no_self_parent (parent_account_id <> id)`; `ck_account_type`; `ck_account_status`.
**Indexes:** primary key; `ix_account_parent (tenant_id, parent_account_id)`; `ix_account_code (tenant_id, code)`; `ix_account_type (tenant_id, account_type)`.
**Relationships:** self-referencing 1:N; 1:N journal lines, budgets and supplier invoice lines.
**Business rules:** The chart of accounts is tenant-wide; legal-entity and property context are carried by books and journal lines. Parent-child cycles are rejected by application logic. Resolves `procurement.supplier_invoice_line.expense_account_id`.
