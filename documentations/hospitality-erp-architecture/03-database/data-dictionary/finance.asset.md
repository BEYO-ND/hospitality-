# `finance.asset`

**Source:** `03-database/schema-definitions/finance.md` (DB-11, ERD C11)
**Schema:** `finance`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `asset_number` | `varchar(60)` | Yes | Unique within tenant |
| `category_id` | `uuid` | Yes | FK → `finance.asset_category.id` |
| `property_id` | `uuid` | No | FK → `property.property.id` |
| `legal_entity_id` | `uuid` | Yes | FK → `organization.legal_entity.id` |
| `accounting_book_id` | `uuid` | Yes | FK → `finance.accounting_book.id` |
| `acquisition_date` | `date` | Yes | — |
| `acquisition_cost` | `numeric(18,4)` | Yes | Tenant currency |
| `accumulated_depreciation` | `numeric(18,4)` | Yes | Default `0` |
| `status` | `varchar(20)` | Yes | `in_service`, `disposed`, `written_off` |
| `journal_entry_id` | `uuid` | No | Acquisition/disposal journal |

**Owner:** H Finance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, category_id) → finance.asset_category(tenant_id, id)`; `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, legal_entity_id) → organization.legal_entity(tenant_id, id)`; `(tenant_id, accounting_book_id) → finance.accounting_book(tenant_id, id)`; `(tenant_id, journal_entry_id) → finance.journal_entry(tenant_id, id)`.
**Constraints:** `uq_asset_number (tenant_id, asset_number)`; `uq_asset_tenant_id (tenant_id, id)` for composite FKs; `ck_asset_costs (acquisition_cost >= 0 AND accumulated_depreciation >= 0 AND accumulated_depreciation <= acquisition_cost)`; `ck_asset_status`.
**Indexes:** primary key; `ix_asset_category (tenant_id, category_id)`; `ix_asset_property (tenant_id, property_id)`; `ix_asset_book (tenant_id, accounting_book_id)`.
**Relationships:** N:1 category, optional property, legal entity, book, journal; 1:N depreciation rows.
**Business rules:** The asset master is separate from the Maintenance asset register (module L); Maintenance tracks work/condition, Finance tracks cost and depreciation. Disposal or write-off posts a journal and does not delete history.
