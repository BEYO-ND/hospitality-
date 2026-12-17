# `guests.payment_allocation`

**Source:** `03-database/schema-definitions/guests-folios.md` (DB-05, ERD C05)
**Schema:** `guests`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `payment_id` | `uuid` | Yes | FK → `guests.folio_payment.id` |
| `folio_line_id` | `uuid` | Yes | FK → `guests.folio_line.id` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `allocated_at` | `timestamptz` | Yes | — |
| `created_at` | `timestamptz` | Yes | — |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, payment_id) → guests.folio_payment(tenant_id, property_id, id)`; `(tenant_id, property_id, folio_line_id) → guests.folio_line(tenant_id, property_id, id)`.
**Constraints:** `ck_payment_allocation_amount (amount > 0)`. Application-enforced invariant: payment and line belong to the same folio.
**Indexes:** primary key; `ix_allocation_payment (tenant_id, payment_id)`; `ix_allocation_line (tenant_id, folio_line_id)`; `ix_allocation_property (tenant_id, property_id, allocated_at)`.
**Relationships:** N:1 payment; N:1 folio line.
**Business rules:** One payment may cover many lines and one line may receive many payments. Sum of allocations for a payment must not exceed its captured amount; sum for a line must not exceed its active amount. Allocations are immutable; corrections use reversal lines and new payments/refunds. The folio balance is derived from allocations, not from a stored mutable total.
