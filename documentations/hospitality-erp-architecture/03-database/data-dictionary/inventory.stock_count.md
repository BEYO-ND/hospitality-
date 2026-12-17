# `inventory.stock_count`

**Source:** `03-database/schema-definitions/inventory.md` (DB-08, ERD C08)
**Schema:** `inventory`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `warehouse_id` | `uuid` | Yes | FK → `inventory.warehouse.id` |
| `count_number` | `varchar(40)` | Yes | Unique within warehouse |
| `counted_at` | `timestamptz` | Yes | — |
| `status` | `varchar(20)` | Yes | `draft`, `posted`, `cancelled` |
| `posted_by` | `uuid` | No | FK → `identity.user.id` |
| `posted_at` | `timestamptz` | No | — |
| `notes` | `text` | No | — |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** F Inventory · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id, warehouse_id) → inventory.warehouse(tenant_id, property_id, id)`; `posted_by`, `created_by → identity.user(id)`.
**Constraints:** `uq_stock_count_number (tenant_id, warehouse_id, count_number)`; `uq_stock_count_scope_id (tenant_id, property_id, id)`; `ck_stock_count_post (status <> 'posted' OR (posted_by IS NOT NULL AND posted_at IS NOT NULL))`; `ck_stock_count_status`.
**Indexes:** primary key; `ix_stock_count_warehouse (tenant_id, warehouse_id, counted_at DESC)`; `ix_stock_count_status (tenant_id, status)`.
**Relationships:** N:1 warehouse; 1:N count lines.
**Business rules:** A draft count can be edited. Posting creates `count_adjustment` stock movements for every non-zero variance and makes the count immutable. Cancellation creates no movements. No QR/RFID scan is implied.
