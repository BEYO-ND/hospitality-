# `finance.consolidation_group`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `organization_id` | `uuid` | Yes | Root organization; FK → `organization.organization.id` |
| `code` | `varchar(40)` | Yes | Unique within tenant |
| `name` | `varchar(160)` | Yes | — |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, organization_id) → organization.organization(tenant_id, id)`.
**Constraints:** `uq_consolidation_group_code (tenant_id, code)`; `uq_consolidation_group_tenant_id (tenant_id, id)` for composite FKs; `ck_consolidation_group_status`.
**Indexes:** primary key; `ix_consolidation_group_org (tenant_id, organization_id)`.
**Relationships:** N:1 root organization; 1:N members; 1:N eliminations.
**Business rules:** Defines the aggregation boundary for group statements (BR-ACC-01). It does not store P&L or balance-sheet figures; those are reporting read models.
