# `billing.usage_adjustment`

**Source:** `03-database/schema-definitions/billing.md` (DB-14, ERD C14)
**Schema:** `billing`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `usage_summary_id` | `uuid` | Yes | FK → `billing.usage_summary.id` |
| `reference` | `varchar(120)` | No | Idempotency key from the source job or administrator action |
| `delta_quantity` | `numeric(18,4)` | Yes | Signed; may be `0` when only amount changes |
| `amount` | `numeric(18,4)` | Yes | Signed; tenant currency |
| `reason` | `text` | Yes | — |
| `status` | `varchar(20)` | Yes | `draft`, `applied`, `reversed` |
| `applied_invoice_line_id` | `uuid` | No | FK → `billing.saas_invoice_line.id` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** A Platform and SaaS · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `tenant_id → tenancy.tenant(id)`; `(tenant_id, usage_summary_id) → billing.usage_summary(tenant_id, id)`; `(tenant_id, applied_invoice_line_id) → billing.saas_invoice_line(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_usage_adjustment_tenant_id (tenant_id, id)` for composite FKs; partial unique `uq_usage_adjustment_reference (tenant_id, reference) WHERE reference IS NOT NULL`; `ck_usage_adjustment_nonzero (delta_quantity <> 0 OR amount <> 0)`; `ck_usage_adjustment_applied (status <> 'applied' OR applied_invoice_line_id IS NOT NULL)`; `ck_usage_adjustment_status`.
**Indexes:** primary key; `ix_usage_adjustment_summary (tenant_id, usage_summary_id)`; `ix_usage_adjustment_line (tenant_id, applied_invoice_line_id)`.
**Relationships:** N:1 usage summary; N:1 optional invoice line.
**Business rules:** Append-only and immutable. A reversal is a new row with opposite effect, never an edit or delete. An adjustment is applied as a separate invoice line of type `usage_adjustment`; it never rewrites a finalized summary.
