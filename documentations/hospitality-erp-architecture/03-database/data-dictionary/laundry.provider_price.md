# `laundry.provider_price`

**Source:** `03-database/schema-definitions/laundry.md` (DB-10, ERD C10)
**Schema:** `laundry`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `provider_id` | `uuid` | Yes | FK → `laundry.provider.id` |
| `linen_type_id` | `uuid` | Yes | FK → `laundry.linen_type.id` |
| `unit_price` | `numeric(18,4)` | Yes | Tenant currency |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** I Laundry · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, provider_id) → laundry.provider(tenant_id, id)`; `(tenant_id, linen_type_id) → laundry.linen_type(tenant_id, id)`.
**Constraints:** `uq_provider_price (tenant_id, provider_id, linen_type_id, effective_from)`; `ck_provider_price_amount (unit_price >= 0)`; `ck_provider_price_dates (effective_to IS NULL OR effective_to >= effective_from)`; `ck_provider_price_status`.
**Indexes:** primary key; `ix_provider_price_provider (tenant_id, provider_id)`; `ix_provider_price_effective (tenant_id, effective_from, effective_to)`.
**Relationships:** N:1 provider; N:1 linen type.
**Business rules:** Provider prices are effective-dated and used to snapshot `unit_cost` on outsourced job lines. The applied price is never re-read from this table after a job is completed. No external price feed or platform contract is modelled.
