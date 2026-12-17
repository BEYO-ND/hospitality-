# `billing.saas_payment_allocation`

**Source:** `03-database/schema-definitions/billing.md` (DB-14, ERD C14)
**Schema:** `billing`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `payment_id` | `uuid` | Yes | FK → `billing.saas_payment.id` |
| `invoice_id` | `uuid` | Yes | FK → `billing.saas_invoice.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `allocated_at` | `timestamptz` | Yes | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, payment_id) → billing.saas_payment(tenant_id, id)`; `(tenant_id, invoice_id) → billing.saas_invoice(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_payment_allocation (tenant_id, payment_id, invoice_id)`; `uq_saas_payment_allocation_tenant_id (tenant_id, id)` for composite FKs; `ck_saas_payment_allocation_amount (amount > 0)`.
**Indexes:** primary key; `ix_payment_allocation_payment (tenant_id, payment_id)`; `ix_payment_allocation_invoice (tenant_id, invoice_id)`.
**Relationships:** N:1 payment, N:1 SaaS invoice.
**Business rules:** One payment may settle many invoices; an invoice may receive many payments. Application invariants: total allocations per payment must not exceed `billing.saas_payment.amount`, and total allocations per invoice must not exceed its balance. Allocations are append-only; a reversal creates a compensating allocation reference in a new corrective payment, never a delete. Closed billing periods reject new allocations.
