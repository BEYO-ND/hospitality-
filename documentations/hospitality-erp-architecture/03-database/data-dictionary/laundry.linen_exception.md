# `laundry.linen_exception`

**Source:** `03-database/schema-definitions/laundry.md` (DB-10, ERD C10)
**Schema:** `laundry`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `linen_batch_id` | `uuid` | No | FK → `laundry.linen_batch.id` |
| `job_line_id` | `uuid` | No | FK → `laundry.job_line.id` |
| `exception_type` | `varchar(30)` | Yes | `damaged`, `missing`, `replacement` |
| `quantity` | `numeric(18,4)` | Yes | — |
| `replacement_linen_type_id` | `uuid` | No | FK → `laundry.linen_type.id`; required for `replacement` |
| `unit_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `total_cost` | `numeric(18,4)` | Yes | `quantity * unit_cost` |
| `stock_movement_id` | `uuid` | No | FK → `inventory.stock_movement.id` |
| `finance_journal_line_id` | `uuid` | No | Tenant-aware FK confirmed by DB-11 → `finance.journal_line.id` |
| `status` | `varchar(20)` | Yes | `open`, `resolved`, `written_off` |
| `resolved_at` | `timestamptz` | No | — |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, linen_batch_id) → laundry.linen_batch(tenant_id, property_id, id)`; `(tenant_id, property_id, job_line_id) → laundry.job_line(tenant_id, property_id, id)`; `(tenant_id, replacement_linen_type_id) → laundry.linen_type(tenant_id, id)`; `(tenant_id, stock_movement_id) → inventory.stock_movement(tenant_id, id)`; `(tenant_id, finance_journal_line_id) → finance.journal_line(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `ck_exception_amounts (quantity > 0 AND unit_cost >= 0 AND total_cost >= 0)`; `ck_exception_replacement (exception_type <> 'replacement' OR replacement_linen_type_id IS NOT NULL)`; `ck_exception_resolve (status = 'open' OR resolved_at IS NOT NULL)`; `ck_exception_status`.
**Indexes:** primary key; `ix_exception_batch (tenant_id, linen_batch_id)`; `ix_exception_type (tenant_id, exception_type, created_at DESC)`; `ix_exception_movement (tenant_id, stock_movement_id)`.
**Relationships:** N:1 optional batch/job line/replacement type/movement/journal line; N:1 creating user.
**Business rules:** Implements BR-LAU-05. Damage and missing exceptions are created automatically by condition-log transitions; replacement exceptions create a new linen batch and an Inventory receipt. Any stock effect goes through Inventory; any expense journal is owned by Finance and referenced only after posting. No QR/RFID identification is used.
