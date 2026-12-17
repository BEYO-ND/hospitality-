# `hr.payroll_line_detail`

**Source:** `03-database/schema-definitions/hr.md` (DB-12, ERD C12)
**Schema:** `hr`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `payroll_run_line_id` | `uuid` | Yes | FK → `hr.payroll_run_line.id` |
| `payroll_component_id` | `uuid` | Yes | FK → `hr.payroll_component.id` |
| `quantity` | `numeric(12,4)` | No | Hours or units where applicable |
| `rate` | `numeric(18,4)` | No | Snapshot, tenant currency |
| `amount` | `numeric(18,4)` | Yes | Snapshot, tenant currency |
| `is_taxable_snapshot` | `boolean` | Yes | Snapshot from component |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** J HR · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, payroll_run_line_id) → hr.payroll_run_line(tenant_id, id)`; `(tenant_id, payroll_component_id) → hr.payroll_component(tenant_id, id)`.
**Constraints:** `uq_payroll_line_detail (tenant_id, payroll_run_line_id, payroll_component_id)`; `ck_payroll_detail_amount (amount >= 0 AND (quantity IS NULL OR quantity >= 0) AND (rate IS NULL OR rate >= 0))`.
**Indexes:** primary key; `ix_payroll_detail_line (tenant_id, payroll_run_line_id)`; `ix_payroll_detail_component (tenant_id, payroll_component_id)`.
**Relationships:** N:1 payroll run line; N:1 payroll component.
**Business rules:** Append-only breakdown of the line totals. Component type, rate and taxable flag are snapshotted so later catalogue edits cannot change a calculated or posted run. Sums must match `hr.payroll_run_line.gross_amount` and `deductions_amount` by component type, enforced by application on calculation.
