# `finance.payment_allocation`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `payment_id` | `uuid` | Yes | FK → `finance.payment.id` |
| `ap_invoice_id` | `uuid` | No | FK → `finance.ap_invoice.id` |
| `ar_invoice_id` | `uuid` | No | FK → `finance.ar_invoice.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `allocated_at` | `timestamptz` | Yes | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, payment_id) → finance.payment(tenant_id, id)`; `(tenant_id, ap_invoice_id) → finance.ap_invoice(tenant_id, id)`; `(tenant_id, ar_invoice_id) → finance.ar_invoice(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `ck_allocation_target ((ap_invoice_id IS NOT NULL AND ar_invoice_id IS NULL) OR (ap_invoice_id IS NULL AND ar_invoice_id IS NOT NULL))`; `ck_allocation_amount (amount > 0)`; expression unique `uq_payment_allocation (tenant_id, payment_id, COALESCE(ap_invoice_id, '00000000-0000-0000-0000-000000000000'::uuid), COALESCE(ar_invoice_id, '00000000-0000-0000-0000-000000000000'::uuid))`.
**Indexes:** primary key; `ix_allocation_payment (tenant_id, payment_id)`; `ix_allocation_ap (tenant_id, ap_invoice_id)`; `ix_allocation_ar (tenant_id, ar_invoice_id)`.
**Relationships:** N:1 payment and one AP or AR invoice.
**Business rules:** Allocations are immutable; corrections use reversal payments and new allocations. Sum of allocations for a payment must not exceed its amount, and for an invoice must not exceed its outstanding balance. Invoice balance is derived from allocations.
