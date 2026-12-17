# `hr.expense_category`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `requires_receipt` | `boolean` | Yes | Default `true` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `created_by → identity.user(id)`.
**Constraints:** `uq_expense_category_code (tenant_id, code)`; `uq_expense_category_tenant_id (tenant_id, id)` for composite FKs; `ck_expense_category_status`.
**Indexes:** primary key; `ix_expense_category_code (tenant_id, code)`.
**Relationships:** 1:N employee expense lines.
**Business rules:** Tenant-defined reimbursement categories. No receipt file is stored here; `receipt_reference` is an internal object-storage key owned by the document service.
