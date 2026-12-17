# `hr.employee_expense`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `employee_id` | `uuid` | Yes | FK → `hr.employee.id` |
| `expense_number` | `varchar(60)` | Yes | Unique within tenant |
| `submitted_at` | `timestamptz` | No | — |
| `total_amount` | `numeric(18,4)` | Yes | Tenant currency |
| `status` | `varchar(20)` | Yes | `draft`, `submitted`, `approved`, `rejected`, `reimbursed`, `cancelled` |
| `approval_id` | `uuid` | No | FK → `identity.sensitive_action_approval.id` |
| `approved_by` | `uuid` | No | FK → `identity.user.id` |
| `approved_at` | `timestamptz` | No | — |
| `payment_id` | `uuid` | No | FK → `finance.payment.id`; set by Finance |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id`; set by Finance |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, approval_id) → identity.sensitive_action_approval(tenant_id, id)`; `(tenant_id, payment_id) → finance.payment(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `approved_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_employee_expense_number (tenant_id, expense_number)`; `uq_expense_tenant_id (tenant_id, id)` for composite FKs; `uq_expense_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_expense_amount (total_amount >= 0)`; `ck_expense_submit (status = 'draft' OR submitted_at IS NOT NULL)`; `ck_expense_approve (status IN ('approved','reimbursed') OR (approved_by IS NULL AND approved_at IS NULL))`; `ck_expense_reimburse (status <> 'reimbursed' OR (payment_id IS NOT NULL AND journal_entry_id IS NOT NULL))`; `ck_expense_status`.
**Indexes:** primary key; `ix_expense_employee (tenant_id, employee_id, created_at DESC)`; `ix_expense_property (tenant_id, property_id, status)`; `ix_expense_payment (tenant_id, payment_id)`.
**Relationships:** N:1 property, employee, optional approval/payment/journal; 1:N lines.
**Business rules:** HR owns the claim workflow. Finance alone posts the reimbursement journal and executes the payment, then returns the references. An approved claim is immutable except for rejection before reimbursement or cancellation by a new corrective claim. No external expense or payment platform is integrated.
