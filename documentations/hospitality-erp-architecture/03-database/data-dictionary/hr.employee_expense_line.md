# `hr.employee_expense_line`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `expense_id` | `uuid` | Yes | FK → `hr.employee_expense.id` |
| `line_no` | `integer` | Yes | — |
| `expense_category_id` | `uuid` | Yes | FK → `hr.expense_category.id` |
| `expense_date` | `date` | Yes | — |
| `description` | `varchar(255)` | Yes | — |
| `amount` | `numeric(18,4)` | Yes | Tenant currency, exclusive of tax |
| `tax_code_id` | `uuid` | No | FK → `finance.tax_code.id` (DB-11) |
| `tax_rate` | `numeric(12,6)` | No | Snapshot, never re-read |
| `tax_amount` | `numeric(18,4)` | Yes | Default `0`; snapshot |
| `receipt_reference` | `varchar(200)` | No | Internal object key; no QR/RFID |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, expense_id) → hr.employee_expense(tenant_id, property_id, id)`; `(tenant_id, expense_category_id) → hr.expense_category(tenant_id, id)`; `(tenant_id, tax_code_id) → finance.tax_code(tenant_id, id)`.
**Constraints:** `uq_expense_line (tenant_id, expense_id, line_no)`; `ck_expense_line_amount (amount >= 0 AND tax_amount >= 0)`; `ck_expense_line_tax (tax_code_id IS NULL OR tax_rate IS NOT NULL)`. Application-enforced invariant: `requires_receipt` on the category requires `receipt_reference`.
**Indexes:** primary key; `ix_expense_line_expense (tenant_id, expense_id, line_no)`; `ix_expense_line_category (tenant_id, expense_category_id)`; `ix_expense_line_tax_code (tenant_id, tax_code_id)`.
**Relationships:** N:1 expense, category, optional tax code.
**Business rules:** Tax is snapshotted using the generic DB-11 tax framework; no jurisdiction-specific rate is hardcoded (R-09). Sum of lines plus tax must match `hr.employee_expense.total_amount`, enforced on write. A line is immutable once its claim is approved.
