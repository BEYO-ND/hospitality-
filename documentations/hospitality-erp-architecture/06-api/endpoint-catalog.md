# Endpoint Catalog (Blueprint Index)

**Document ID:** API-01
**Status:** Representative blueprint index derived from the logical models. The full OpenAPI schema is written during implementation.

All paths are relative to `/api/v1` (R-17 confirmed). `{id}` values are always resolved inside the caller's tenant.

**Implementation status:** this catalog is the representative blueprint index. The routes actually implemented in the current build live in `hospitality-erp/backend/app/api/` and are authoritative for what exists; several blueprint endpoints are not implemented yet and some implemented helpers (for example stock counts, platform administration and reports) extend this index.

---

## 1. Platform and tenancy (A/B)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| POST | `/tenants` | `platform.tenant.create` | Provision a tenant |
| POST | `/tenants/{id}/invitations` | `platform.tenant.invite` | Invite the first admin |
| POST | `/invitations/{token}/accept` | authenticated user | Accept an invitation |
| GET | `/tenants/{id}` | `platform.tenant.read` | Read tenant |
| PATCH | `/tenants/{id}` | `platform.tenant.update` | Update tenant |
| GET/POST | `/organizations` | `organization.read` / `.create` | List or create organizations |
| GET/POST | `/legal-entities` | `organization.legal_entity.read` / `.create` | Legal entities |
| GET/POST | `/properties` | `property.read` / `.create` | Properties |
| GET/POST | `/properties/{id}/departments` | `property.department.read` / `.create` | Departments |
| GET/POST | `/properties/{id}/legal-entity-mappings` | `property.legal_entity.read` / `.create` | Property↔legal entity |

## 2. Identity and access (C)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| POST | `/auth/login` | public | Authenticate |
| POST | `/auth/password-reset` | public | Request reset |
| GET/POST | `/memberships` | `identity.membership.read` / `.invite` | Memberships |
| GET/POST | `/roles` | `identity.role.read` / `.create` | Roles |
| PUT | `/memberships/{id}/roles` | `identity.membership_role.assign` | Assign roles |
| POST | `/memberships/{id}/scoped-roles` | `identity.scoped_role.assign` | Gated R-12 |
| POST | `/approvals/{id}/decision` | `identity.approval.decide` | Sensitive approval |

## 3. PMS and guests (D)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET/POST | `/accommodation-categories` | `pms.category.read` / `.create` | Room types |
| GET/POST | `/accommodation-units` | `pms.unit.read` / `.create` | Units |
| GET/POST | `/rate-plans` | `pms.rate_plan.read` / `.create` | Rate plans |
| POST | `/rate-plans/{id}/versions` | `pms.rate_plan.version` | New immutable version |
| GET/POST | `/reservations` | `pms.reservation.read` / `.create` | Reservations |
| POST | `/reservations/{id}/check-in` | `pms.reservation.checkin` | Check in |
| POST | `/reservations/{id}/check-out` | `pms.reservation.checkout` | Check out |
| POST | `/reservations/{id}/cancel` | `pms.reservation.cancel` | Cancel |
| PUT | `/reservations/{id}` | `pms.reservation.update` | Update dates, unit or occupancy |
| GET/POST | `/guest-profiles` | `guests.profile.read` / `.create` | Guest profiles |
| GET/POST | `/folios` | `guests.folio.read` / `.open` | Folios |
| POST | `/folios/{id}/lines` | `guests.folio.post_line` | Post a line |
| POST | `/folios/{id}/payments` | `guests.payment.record` | Record payment |
| POST | `/deposits` | `guests.deposit.record` | Record deposit |
| POST | `/refunds` | `guests.refund.request` | Request refund |
| POST | `/refunds/{id}/approve` | `guests.refund.approve` | Approve refund |

## 4. Restaurant and POS (E)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET/POST | `/outlets` | `restaurant.outlet.read` / `.create` | Outlets |
| GET/POST | `/menus` | `restaurant.menu.read` / `.create` | Menus |
| GET/POST | `/menu-items` | `restaurant.menu_item.read` / `.create` | Menu items |
| GET/POST | `/meal-packages` | `restaurant.package.read` / `.create` | Meal packages (R-20) |
| GET/POST | `/recipes` | `restaurant.recipe.read` / `.create` | Recipes |
| GET/POST | `/orders` | `restaurant.order.read` / `.create` | Orders |
| POST | `/orders/{id}/submit` | `restaurant.order.submit` | Send to kitchen |
| POST | `/orders/{id}/folio-charge` | `restaurant.order.charge_folio` | Charge to folio |
| POST | `/orders/{id}/payments` | `restaurant.payment.record` | Record payment |
| POST | `/kitchen-tickets/{id}/prepared` | `restaurant.kitchen.update` | Prepared quantities |

## 5. Inventory and procurement (F/G)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET/POST | `/items` | `inventory.item.read` / `.create` | Stock items |
| GET/POST | `/warehouses` | `inventory.warehouse.read` / `.create` | Warehouses |
| GET/POST | `/stock-movements` | `inventory.movement.read` / `.create` | Issue/consumption |
| GET/POST | `/stock-counts` | `inventory.count.read` / `.create` | Counts |
| POST | `/stock-counts/{id}/post` | `inventory.count.post` | Post adjustments |
| GET/POST | `/suppliers` | `procurement.supplier.read` / `.create` | Suppliers |
| GET/POST | `/purchase-requests` | `procurement.request.read` / `.create` | Requests |
| POST | `/purchase-requests/{id}/submit` | `procurement.request.submit` | Submit |
| POST | `/purchase-requests/{id}/approve` | `procurement.request.approve` | Approve/reject |
| GET/POST | `/purchase-orders` | `procurement.order.read` / `.create` | Orders |
| POST | `/purchase-orders/{id}/issue` | `procurement.order.issue` | Issue |
| POST | `/goods-receipts` | `procurement.receipt.create` | Receive goods |
| POST | `/supplier-invoices` | `procurement.invoice.create` | Record invoice |
| POST | `/supplier-payment-requests` | `procurement.payment.request` | Payment request |

## 6. Finance (H)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET/POST | `/accounting-books` | `finance.book.read` / `.create` | Books |
| GET/POST | `/accounts` | `finance.account.read` / `.create` | Chart of accounts |
| GET/POST | `/tax-codes` | `finance.tax.read` / `.create` | Generic tax framework |
| GET/POST | `/journal-entries` | `finance.journal.read` / `.create` | Journals |
| POST | `/journal-entries/{id}/post` | `finance.journal.post` | Post |
| POST | `/journal-entries/{id}/reverse` | `finance.journal.reverse` | Reverse |
| GET/POST | `/bank-reconciliations` | `finance.reconciliation.read` / `.create` | Reconcile |
| GET/POST | `/assets` | `finance.asset.read` / `.create` | Fixed assets |
| POST | `/depreciation-runs` | `finance.depreciation.run` | Depreciation |

## 7. Laundry and operations (I/K/L)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET/POST | `/laundry-jobs` | `laundry.job.read` / `.create` | Jobs |
| POST | `/laundry-jobs/{id}/dispatch` | `laundry.job.dispatch` | Dispatch |
| POST | `/laundry-jobs/{id}/receive` | `laundry.job.receive` | Receive |
| POST | `/laundry-jobs/{id}/complete` | `laundry.job.complete` | Complete |
| POST | `/linen-batches/{id}/condition` | `laundry.condition.change` | Change condition (R-21) |
| GET | `/room-status/{unitId}` | `operations.room_status.read` | Current room status |
| PUT | `/room-status/{unitId}` | `operations.room_status.update` | Update room status |
| GET/POST | `/housekeeping-tasks` | `operations.housekeeping.read` / `.create` | Tasks |
| GET/POST | `/maintenance-requests` | `operations.maintenance.request` | Requests |
| GET/POST | `/work-orders` | `operations.work_order.read` / `.create` | Work orders |

## 8. HR (J)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET/POST | `/employees` | `hr.employee.read` / `.create` | Employees |
| POST | `/employees/{id}/contracts` | `hr.contract.create` | Contracts |
| POST | `/employees/{id}/assignments` | `hr.assignment.create` | Assignments |
| POST | `/attendance/clock-in` | `hr.attendance.record` | Clock in |
| POST | `/attendance/{id}/clock-out` | `hr.attendance.record` | Clock out |
| POST | `/attendance/{id}/corrections` | `hr.attendance.correct` | Correction |
| GET/POST | `/leave-requests` | `hr.leave.request` | Leave requests |
| POST | `/leave-requests/{id}/approve` | `hr.leave.approve` | Approve/reject |
| GET/POST | `/payroll-runs` | `hr.payroll.read` / `.create` | Payroll runs |
| POST | `/payroll-runs/{id}/calculate` | `hr.payroll.calculate` | Calculate |
| POST | `/payroll-runs/{id}/approve` | `hr.payroll.approve` | Approve |
| POST | `/payroll-runs/{id}/post` | `finance.payroll.post` | Post via Finance |
| GET/POST | `/employee-expenses` | `hr.expense.read` / `.create` | Expense claims |

## 9. SaaS billing (A/N)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET/POST | `/subscriptions` | `platform.subscription.read` / `.manage` | Subscriptions |
| POST | `/subscriptions/{id}/changes` | `platform.subscription.change` | Plan/module/property changes |
| GET/POST | `/billing-periods` | `platform.billing.read` / `.manage` | SaaS periods |
| POST | `/billing-periods/{id}/invoice` | `platform.billing.issue` | Issue regular invoice |
| GET | `/usage-records` | `platform.billing.read` | Metered usage |
| POST | `/saas-payments` | `platform.billing.pay` | Record SaaS payment |
| POST | `/saas-payments/{id}/allocations` | `platform.billing.pay` | Allocate payment |

## 10. Integrations and audit (N)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| GET/POST | `/integration-connections` | `integrations.connection.read` / `.manage` | Connections |
| GET/POST | `/webhook-endpoints` | `integrations.webhook.manage` | Endpoints |
| GET | `/outbox-events` | `integrations.outbox.read` | Inspect outbox |
| GET | `/dead-letters` | `integrations.outbox.read` | Dead-letter inspection |
| GET/POST | `/notification-templates` | `notifications.template.read` / `.manage` | Templates |
| GET | `/notifications` | `notifications.read` | Notifications and deliveries |
| GET | `/audit-log` | `audit.read` | Platform audit log |
