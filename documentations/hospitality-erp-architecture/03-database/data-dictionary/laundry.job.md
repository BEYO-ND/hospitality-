# `laundry.job`

**Source:** `03-database/schema-definitions/laundry.md` (DB-10, ERD C10)
**Schema:** `laundry`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | FK → `property.property.id` |
| `provider_id` | `uuid` | No | FK → `laundry.provider.id`; required when outsourced |
| `supplier_invoice_id` | `uuid` | No | FK → `procurement.supplier_invoice.id` |
| `job_number` | `varchar(40)` | Yes | Unique within property |
| `service_mode` | `varchar(20)` | Yes | `internal`, `outsourced` |
| `job_type` | `varchar(30)` | Yes | `wash`, `dry_clean`, `repair`, `other` |
| `status` | `varchar(20)` | Yes | `draft`, `collected`, `dispatched`, `received`, `completed`, `cancelled` |
| `collected_at` | `timestamptz` | No | — |
| `dispatch_at` | `timestamptz` | No | — |
| `expected_at` | `timestamptz` | No | — |
| `received_at` | `timestamptz` | No | — |
| `completed_at` | `timestamptz` | No | — |
| `total_cost` | `numeric(18,4)` | Yes | Default `0`; tenant currency |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, provider_id) → laundry.provider(tenant_id, id)`; `(tenant_id, property_id, supplier_invoice_id) → procurement.supplier_invoice(tenant_id, property_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_laundry_job_number (tenant_id, property_id, job_number)`; `uq_laundry_job_scope_id (tenant_id, property_id, id)`; `ck_job_provider ((service_mode = 'outsourced' AND provider_id IS NOT NULL) OR (service_mode = 'internal' AND provider_id IS NULL))`; `ck_job_dispatch (dispatch_at IS NULL OR collected_at IS NULL OR dispatch_at >= collected_at)`; `ck_job_receive (received_at IS NULL OR dispatch_at IS NULL OR received_at >= dispatch_at)`; `ck_job_cost (total_cost >= 0)`; `ck_laundry_job_status`.
**Indexes:** primary key; `ix_laundry_job_property (tenant_id, property_id)`; `ix_laundry_job_provider (tenant_id, provider_id)`; `ix_laundry_job_status (tenant_id, status, created_at DESC)`.
**Relationships:** N:1 property, optional provider/supplier invoice; 1:N lines; 1:N events.
**Business rules:** Internal jobs have no provider; outsourced jobs require one. An outsourced job may reference the Procurement supplier invoice created from the linked provider's supplier. Completion publishes `laundry.job.completed` as the R-14 usage event through the outbox. No external laundry platform event is consumed.
