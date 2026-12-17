# `finance.bank_account`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `bank_name` | `varchar(160)` | Yes | — |
| `account_number_masked` | `varchar(40)` | Yes | Masked; no full account number stored |
| `account_type` | `varchar(30)` | Yes | `checking`, `savings`, `cash`, `other` |
| `status` | `varchar(20)` | Yes | `active`, `inactive` |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_bank_account_number (tenant_id, legal_entity_id, account_number_masked)`; `uq_bank_account_tenant_id (tenant_id, id)` for composite FKs; `ck_bank_account_type`; `ck_bank_account_status`.
**Indexes:** primary key; `ix_bank_account_entity (tenant_id, legal_entity_id)`.
**Relationships:** N:1 legal entity; 1:N payments and reconciliations.
**Business rules:** Stores only masked references; no card data, bank credentials or external bank-feed integration. A bank account belongs to one legal entity.
