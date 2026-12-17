# `guests.refund`

**Source:** `03-database/schema-definitions/guests-folios.md` (DB-05, ERD C05)
**Schema:** `guests`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `folio_id` | `uuid` | Yes | FK → `guests.folio.id` |
| `payment_id` | `uuid` | No | FK → `guests.folio_payment.id` being refunded |
| `deposit_id` | `uuid` | No | FK → `guests.deposit.id` being refunded |
| `approval_id` | `uuid` | No | FK → `identity.sensitive_action_approval.id` (DB-03) |
| `amount` | `numeric(18,4)` | Yes | Tenant currency |
| `reason` | `varchar(160)` | Yes | — |
| `status` | `varchar(20)` | Yes | `pending`, `approved`, `processed`, `rejected`, `cancelled` |
| `requested_by` | `uuid` | Yes | FK → `identity.user.id` |
| `approved_by` | `uuid` | No | FK → `identity.user.id` |
| `processed_at` | `timestamptz` | No | — |
| `finance_reference` | `varchar(120)` | No | Set by Finance interface |

**Owner:** D PMS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, folio_id) → guests.folio(tenant_id, property_id, id)`; `(tenant_id, payment_id) → guests.folio_payment(tenant_id, id)`; `(tenant_id, deposit_id) → guests.deposit(tenant_id, id)`; `(tenant_id, approval_id) → identity.sensitive_action_approval(tenant_id, id)`; `requested_by`, `approved_by → identity.user(id)`.
**Constraints:** `ck_refund_amount (amount > 0)`; `ck_refund_target (payment_id IS NOT NULL OR deposit_id IS NOT NULL)`; `ck_refund_status`. Application-enforced invariant: `approved`, `processed` and `rejected` require `approved_by`; `processed` also requires `processed_at`.
**Indexes:** primary key; `ix_refund_folio (tenant_id, folio_id, created_at DESC)`; `ix_refund_status (tenant_id, status)`; `ix_refund_deposit (tenant_id, deposit_id)`; `ix_refund_payment (tenant_id, payment_id)`.
**Relationships:** N:1 folio, optional payment, optional deposit, optional approval; N:1 requesting/approving user.
**Business rules:** Refunds require approval through the generic identity approval gate when the configured threshold is met (DB-03). A processed refund increases the derived folio balance and marks the target payment or deposit as `refunded`. Refunds are posted to Finance through the approved interface; no direct ledger write. Amounts never exceed the remaining captured/refundable target amount.
