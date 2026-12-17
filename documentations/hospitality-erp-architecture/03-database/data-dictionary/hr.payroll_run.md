# `hr.payroll_run`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `financial_period_id` | `uuid` | Yes | FK → `finance.financial_period.id` |
| `run_number` | `varchar(60)` | Yes | Unique within legal entity |
| `run_type` | `varchar(20)` | Yes | `regular`, `bonus`, `off_cycle` |
| `period_start` | `date` | Yes | — |
| `period_end` | `date` | Yes | — |
| `total_gross` | `numeric(18,4)` | Yes | Tenant currency |
| `total_deductions` | `numeric(18,4)` | Yes | Tenant currency |
| `total_net` | `numeric(18,4)` | Yes | `total_gross - total_deductions` |
| `status` | `varchar(20)` | Yes | `draft`, `calculated`, `approved`, `posted`, `cancelled` |
| `calculated_at` | `timestamptz` | No | — |
| `approval_id` | `uuid` | No | FK → `identity.sensitive_action_approval.id` |
| `approved_by` | `uuid` | No | FK → `identity.user.id` |
| `approved_at` | `timestamptz` | No | — |
| `posted_by` | `uuid` | No | FK → `identity.user.id` |
| `posted_at` | `timestamptz` | No | — |
| `journal_entry_id` | `uuid` | No | FK → `finance.journal_entry.id`; set by Finance |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, accounting_book_id, financial_period_id) → finance.financial_period(tenant_id, accounting_book_id, id)`; `(tenant_id, approval_id) → identity.sensitive_action_approval(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`; `approved_by`, `posted_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_payroll_run_number (tenant_id, legal_entity_id, run_number)`; `uq_payroll_run_tenant_id (tenant_id, id)` for composite FKs; `uq_payroll_run_scope_id (tenant_id, accounting_book_id, id)`; `ck_payroll_run_dates (period_start <= period_end)`; `ck_payroll_run_amounts (total_gross >= 0 AND total_deductions >= 0 AND total_net >= 0 AND total_net = total_gross - total_deductions)`; `ck_payroll_run_post (status <> 'posted' OR (journal_entry_id IS NOT NULL AND posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_payroll_run_status`. Application-enforced invariant: `period_start` and `period_end` fall inside the selected `finance.financial_period`.
**Indexes:** primary key; `ix_payroll_run_entity (tenant_id, legal_entity_id, period_start DESC)`; `ix_payroll_run_period (tenant_id, financial_period_id)`; `ix_payroll_run_status (tenant_id, status, period_start DESC)`.
**Relationships:** N:1 legal entity, accounting book, financial period, optional approval/journal; 1:N lines.
**Business rules:** HR calculates and approves a run; Finance posts the approved interface and returns `journal_entry_id`. R-08 applies: a run maps to one fixed calendar month. A posted run is immutable; corrections use a new off-cycle run. No external payroll provider or bank file is generated in v1.
