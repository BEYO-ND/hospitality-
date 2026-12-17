# `billing.saas_payment`

**Source:** `03-database/schema-definitions/billing.md` (DB-14, ERD C14)
**Schema:** `billing`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `payment_number` | `varchar(60)` | Yes | Unique within tenant |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `method` | `varchar(30)` | Yes | `card`, `bank_transfer`, `direct_debit`, `manual`, `other` |
| `provider` | `varchar(40)` | Yes | `internal`, `processor`, `manual` |
| `provider_reference` | `varchar(160)` | No | Processor payment/reference id |
| `paid_at` | `timestamptz` | No | — |
| `status` | `varchar(20)` | Yes | `pending`, `succeeded`, `failed`, `refunded`, `reconciled` |
| `failure_reason` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_saas_payment_number (tenant_id, payment_number)`; `uq_saas_payment_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_saas_payment_provider_reference (tenant_id, provider, provider_reference) WHERE provider_reference IS NOT NULL`; `ck_saas_payment_amount (amount > 0)`; `ck_saas_payment_settled (status NOT IN ('succeeded','reconciled','refunded') OR paid_at IS NOT NULL)`; `ck_saas_payment_failure (status <> 'failed' OR failure_reason IS NOT NULL)`; `ck_saas_payment_status`.
**Indexes:** primary key; `ix_saas_payment_tenant_status (tenant_id, status, paid_at DESC)`; `ix_saas_payment_provider (tenant_id, provider, provider_reference)`.
**Relationships:** N:1 tenant; 1:N payment allocations.
**Business rules:** This is a SaaS subscription payment in the separate SaaS ledger; it never references `finance.payment`, a guest folio or a hotel journal. Processor requests and verified webhook callbacks flow through module N; duplicate callbacks are idempotent by provider reference. A refund sets the original payment status to `refunded` and creates a separate credit invoice line; the original payment row is never edited.
