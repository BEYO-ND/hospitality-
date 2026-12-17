# `laundry.job_line`

**Source:** `03-database/schema-definitions/laundry.md` (DB-10, ERD C10)
**Schema:** `laundry`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `job_id` | `uuid` | Yes | FK → `laundry.job.id` |
| `line_no` | `integer` | Yes | — |
| `linen_type_id` | `uuid` | Yes | FK → `laundry.linen_type.id` |
| `linen_batch_id` | `uuid` | No | FK → `laundry.linen_batch.id` |
| `condition_code` | `varchar(30)` | Yes | Observed condition; FK → `laundry.linen_condition.code` |
| `quantity` | `numeric(18,4)` | Yes | Linen units on this line |
| `unit_cost` | `numeric(18,4)` | Yes | Snapshot from provider price or internal rate; tenant currency |
| `total_cost` | `numeric(18,4)` | Yes | `quantity * unit_cost` |
| `stock_movement_id` | `uuid` | No | FK → `inventory.stock_movement.id` |
| `status` | `varchar(20)` | Yes | `planned`, `collected`, `dispatched`, `received`, `completed`, `cancelled` |

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, job_id) → laundry.job(tenant_id, property_id, id)`; `(tenant_id, linen_type_id) → laundry.linen_type(tenant_id, id)`; `(tenant_id, property_id, linen_batch_id) → laundry.linen_batch(tenant_id, property_id, id)`; `condition_code → laundry.linen_condition(code)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`.
**Constraints:** `uq_laundry_job_line (tenant_id, job_id, line_no)`; `uq_laundry_job_line_scope_id (tenant_id, property_id, id)`; `ck_job_line_amounts (quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_job_line_status`.
**Indexes:** primary key; `ix_job_line_job (tenant_id, job_id)`; `ix_job_line_batch (tenant_id, linen_batch_id)`; `ix_job_line_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 job, linen type, optional batch/condition/movement; 1:N condition logs; 1:N exceptions.
**Business rules:** Condition is observed on the line and mirrored to the linked linen batch through a condition log. Stock effects are created in Inventory with `source_module = 'laundry'`; this line stores the returned movement id only. Batch identity is a number, not a QR/RFID tag. A completed line is immutable except for cancellation by a new corrective job.
