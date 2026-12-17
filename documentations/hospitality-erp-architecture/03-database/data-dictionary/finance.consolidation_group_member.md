# `finance.consolidation_group_member`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `consolidation_group_id` | `uuid` | Yes | FK → `finance.consolidation_group.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `effective_from` | `date` | Yes | — |
| `effective_to` | `date` | No | Null = open-ended |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, consolidation_group_id) → finance.consolidation_group(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`.
**Constraints:** `uq_group_member (tenant_id, consolidation_group_id, legal_entity_id, effective_from)`; `ck_group_member_dates (effective_to IS NULL OR effective_to >= effective_from)`.
**Indexes:** primary key; `ix_group_member_group (tenant_id, consolidation_group_id)`; `ix_group_member_entity (tenant_id, legal_entity_id)`.
**Relationships:** N:1 group/legal entity.
**Business rules:** Membership is effective-dated and never edited in place. A legal entity may belong to one active group at a time, enforced by application logic.
