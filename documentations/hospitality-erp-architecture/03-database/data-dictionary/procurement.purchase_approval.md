# `procurement.purchase_approval`

**Source:** `03-database/schema-definitions/procurement-suppliers.md` (DB-09, ERD C09)
**Schema:** `procurement`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `purchase_request_id` | `uuid` | No | FK → `procurement.purchase_request.id` |
| `purchase_order_id` | `uuid` | No | FK → `procurement.purchase_order.id` |
| `step_no` | `integer` | Yes | — |
| `approver_id` | `uuid` | Yes | FK → `identity.user.id` |
| `decision` | `varchar(20)` | Yes | `pending`, `approved`, `rejected` |
| `decided_at` | `timestamptz` | No | — |
| `comments` | `text` | No | — |

**Owner:** G Procurement · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, purchase_request_id) → procurement.purchase_request(tenant_id, property_id, id)`; `(tenant_id, property_id, purchase_order_id) → procurement.purchase_order(tenant_id, property_id, id)`; `approver_id → identity.user(id)`.
**Constraints:** `ck_approval_target ((purchase_request_id IS NOT NULL AND purchase_order_id IS NULL) OR (purchase_request_id IS NULL AND purchase_order_id IS NOT NULL))`; `ck_approval_decision (decision <> 'pending' OR decided_at IS NULL)`; partial unique `uq_request_approval_step (tenant_id, purchase_request_id, step_no) WHERE purchase_request_id IS NOT NULL`; partial unique `uq_order_approval_step (tenant_id, purchase_order_id, step_no) WHERE purchase_order_id IS NOT NULL`.
**Indexes:** primary key; `ix_approval_request (tenant_id, purchase_request_id)`; `ix_approval_order (tenant_id, purchase_order_id)`; `ix_approval_approver (tenant_id, approver_id)`.
**Relationships:** N:1 request or order; N:1 approver.
**Business rules:** Exactly one target must be set. This is the domain approval required by DB-03; the generic sensitive-action gate does not replace it. Approval history is append-only: a changed decision creates a new step or a new approval record. Every decision is also written to `audit`.
