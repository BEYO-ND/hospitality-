# `guests.folio_payment`

**Source:** `03-database/schema-definitions/guests-folios.md` (DB-05, ERD C05)
**Schema:** `guests`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `folio_id` | `uuid` | Yes | FK → `guests.folio.id` |
| `deposit_id` | `uuid` | No | FK → `guests.deposit.id` when this payment funds a deposit |
| `idempotency_key` | `varchar(120)` | Yes | Unique per folio; prevents duplicate receipts |
| `method` | `varchar(30)` | Yes | `cash`, `card`, `bank_transfer`, `deposit`, `other` |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `paid_at` | `timestamptz` | Yes | — |
| `reference` | `varchar(120)` | No | Internal receipt reference |
| `status` | `varchar(20)` | Yes | `captured`, `voided`, `refunded` |
| `finance_reference` | `varchar(120)` | No | Set by Finance interface |
| `correlation_id` | `uuid` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `(tenant_id, deposit_id) → guests.deposit(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_folio_payment_idempotency (tenant_id, folio_id, idempotency_key)`; `uq_folio_payment_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_payment_per_deposit (tenant_id, deposit_id) WHERE status = 'captured' AND deposit_id IS NOT NULL`; `ck_folio_payment_amount (amount > 0)`; `ck_folio_payment_status`.
**Indexes:** primary key; `ix_folio_payment_folio (tenant_id, folio_id, paid_at DESC)`; `ix_folio_payment_deposit (tenant_id, deposit_id)`; `ix_folio_payment_status (tenant_id, status)`.
**Relationships:** N:1 folio; N:1 optional deposit; 1:N allocations; 1:N refunds.
**Business rules:** Records money received. Card data is never stored; only generic method and internal reference. A refund is a separate `guests.refund` row, not a negative payment. Voided and refunded payments do not reduce the folio balance until a refund is processed. No external payment gateway is integrated in this blueprint.
