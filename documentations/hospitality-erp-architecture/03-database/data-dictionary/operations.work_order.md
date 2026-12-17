# `operations.work_order`

**Source:** `03-database/schema-definitions/operations.md` (DB-13, ERD C13)
**Schema:** `operations`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `uuid` | Yes | — |
| `tenant_id` | `uuid` | Yes | — |
| `property_id` | `uuid` | Yes | — |
| `work_order_number` | `varchar(60)` | Yes | Unique within property |
| `maintenance_request_id` | `uuid` | No | FK → `operations.maintenance_request.id` |
| `asset_id` | `uuid` | No | FK → `operations.maintenance_asset.id` |
| `accommodation_unit_id` | `uuid` | No | FK → `pms.accommodation_unit.id` |
| `work_order_type` | `varchar(30)` | Yes | `corrective`, `preventive`, `inspection_followup`, `other` |
| `status` | `varchar(20)` | Yes | `draft`, `scheduled`, `in_progress`, `completed`, `cancelled` |
| `priority` | `varchar(20)` | Yes | `low`, `normal`, `high`, `urgent` |
| `assigned_to_employee_id` | `uuid` | No | FK → `hr.employee.id` |
| `supplier_id` | `uuid` | No | FK → `procurement.supplier.id`; outsourced repair |
| `scheduled_at` | `timestamptz` | No | — |
| `started_at` | `timestamptz` | No | — |
| `completed_at` | `timestamptz` | No | — |
| `resolution_notes` | `text` | No | — |
| `estimated_cost` | `numeric(18,4)` | Yes | Default `0`; tenant currency |
| `total_cost` | `numeric(18,4)` | Yes | Default `0`; tenant currency |
| `supplier_invoice_id` | `uuid` | No | FK → `procurement.supplier_invoice.id` |
| `journal_line_id` | `uuid` | No | FK → `finance.journal_line.id`; set by Finance |
| `created_by` | `uuid` | Yes | FK → `identity.user.id` |

**Owner:** L Maintenance · **Tenant-owned:** Yes · **PK:** `id uuid`
**FKs:** `(tenant_id, property_id) → property.property(tenant_id, id)`; `(tenant_id, property_id, maintenance_request_id) → operations.maintenance_request(tenant_id, property_id, id)`; `(tenant_id, property_id, asset_id) → operations.maintenance_asset(tenant_id, property_id, id)`; `(tenant_id, property_id, accommodation_unit_id) → pms.accommodation_unit(tenant_id, property_id, id)`; `(tenant_id, assigned_to_employee_id) → hr.employee(tenant_id, id)`; `(tenant_id, supplier_id) → procurement.supplier(tenant_id, id)`; `(tenant_id, property_id, supplier_invoice_id) → procurement.supplier_invoice(tenant_id, property_id, id)`; `(tenant_id, journal_line_id) → finance.journal_line(tenant_id, id)`; `created_by → identity.user(id)`.
**Constraints:** `uq_work_order_number (tenant_id, property_id, work_order_number)`; `uq_work_order_tenant_id (tenant_id, id)` for composite FKs; `uq_work_order_scope_id (tenant_id, property_id, id)` for composite FKs; `ck_work_order_costs (estimated_cost >= 0 AND total_cost >= 0)`; `ck_work_order_dates (started_at IS NULL OR scheduled_at IS NULL OR started_at >= scheduled_at - interval '1 day')`; `ck_work_order_complete (status <> 'completed' OR completed_at IS NOT NULL)`; `ck_work_order_status`; `ck_work_order_priority`. Application-enforced invariant: outsourced repair requires `supplier_id`.
**Indexes:** primary key; `ix_work_order_property (tenant_id, property_id, status, scheduled_at)`; `ix_work_order_request (tenant_id, maintenance_request_id)`; `ix_work_order_asset (tenant_id, asset_id, completed_at DESC)`; `ix_work_order_supplier (tenant_id, supplier_id)`.
**Relationships:** N:1 property, optional request/asset/unit/employee/supplier/invoice/journal line; 1:N lines.
**Business rules:** Repair cost is posted by Finance through the approved interface; Operations stores the returned `journal_line_id` and never writes a journal. Outsourced work uses a Procurement supplier invoice. Completion emits an idempotent event to update request status and, where needed, asset condition. No external maintenance platform is integrated.
