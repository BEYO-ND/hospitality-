# Gap analysis (production readiness)

Investigation of the existing implementation against the architecture blueprint
and the commercial-readiness brief. Status as of 2026-12-23. For the full
code-audited, end-to-end module checklist (backend + DB + UI + analytics +
validation + tests), see [`comprehensive-todo.md`](comprehensive-todo.md).

Legend: **P0** data integrity / critical, **P1** essential business, **P2**
workflow, **P3** UI/UX, **P4** advanced. Status: done, partial, missing.

| # | Module | Existing | Missing / gap | Impact | Pri | Status |
|---|---|---|---|---|---|---|
| 1 | POS → Finance | POS sales, payments, refunds stored in `pos` | No journal posting for POS revenue/tax/cash; no account mapping | Money movements invisible to the GL | P0 | missing (needs account-mapping decision) |
| 2 | PMS → Housekeeping | Room status log, housekeeping tasks API | Check-out does not create a cleaning task; room status not driven by stay | Dirty rooms are managed manually | P0 | partial |
| 3 | POS payments | Payments, split tenders, folio charge, stock issue | Payment + folio + stock are in one transaction (done) | — | P0 | done |
| 4 | Front desk | Reservation list, transitions, folio | No arrival/departure/in-house workspace; no room change/upgrade UI | Slow front-desk operations | P1 | partial |
| 5 | Guest CRM | Guest profiles, folios, history tables | No VIP/preferences/loyalty/documents, duplicate detection or 360 view | Weak guest experience | P1 | partial |
| 6 | Approvals | Refund approval, leave/expense approvals | No unified approval inbox, delegation or escalation | Approvals are scattered | P1 | partial |
| 7 | Property management | Organization/property/department APIs | No property management screen; no branding/contact/hours/numbering settings | Admin work needs the API | P1 | partial |
| 8 | Finance reporting | Journal, AP/AR APIs, basic reports | P&L, balance sheet, cash flow, aging, budget-vs-actual screens | Decisions lack reports | P1 | partial |
| 9 | Kitchen display | Kitchen tickets + prepared API | No KDS board until this change | Kitchen works blind | P2 | done (this change) |
| 10 | Restaurant workspace | Outlets, menus, orders, payments | No table management, menu editor, order split/transfer, modifiers/variants | Limited floor operations | P2 | partial |
| 11 | Procurement | Requests, approvals, orders, receipts, invoices | Quotations/comparison, partial deliveries UI, returns UI, supplier performance | Purchasing is incomplete | P2 | partial |
| 12 | Laundry | Jobs, batches, providers, condition logs | Housekeeping collection workflow, dashboards, damage/loss reports, cost analysis | Operational blind spots | P2 | partial |
| 13 | HR workspace | Employees, contracts, leave, attendance, payroll | Leave calendar, attendance corrections UI, payslips, department availability | HR is API-heavy | P2 | partial |
| 14 | Inventory intelligence | Ledger, balances, counts | Transfer/adjustment UI, low-stock/expiry alerts, valuation and slow-moving reports | Stock insight limited | P2 | partial |
| 15 | Global search | Command palette for navigation | No search across records (guests, reservations, invoices, items…) | Slow navigation | P3 | missing |
| 16 | Module workspaces | DataTable + forms per module | Most modules share a generic CRUD layout instead of workflow boards | Less efficient than a premium ERP | P3 | partial |
| 17 | Reporting center | Reports page (occupancy, revenue, stock) | No report catalog, saved filters, scheduled reports, PDF export | Limited analytics | P3 | partial |
| 18 | Platform dashboard | Chips with tenant/admin/user counts | No subscription revenue, module adoption, onboarding or queue widgets | Ops visibility limited | P3 | partial |
| 19 | Subscription mgmt | Plans, periods, invoices, usage APIs | Upgrade/downgrade UI, grace periods, dunning, user-based tiers | Commercial gaps | P2 | partial |
| 20 | Notification center | In-app inbox, templates, deliveries | Preferences, categories, actionable notifications, reminders | Noise without control | P3 | partial |
| 21 | Global table preferences | DataTable preferences per membership | Server-side pagination not wired for the biggest lists | Scale limit | P3 | partial |
| 22 | E2E coverage | 3 mocked Playwright flows | No full-stack E2E (real API + database) for the 12 listed workflows | Regressions can slip | P1 | partial |
| 23 | Performance | Bundle budget, FK index and N+1 audits | No load test or measured API latency baseline | Unknown at scale | P2 | partial |
| 24 | POS device UI | Pairing and short-session APIs | No tablet pairing screen; POS uses the dashboard login | Deployment friction | P3 | partial |
| 25 | Room amenities/media | Room categories and units | No room features, amenities, images | Weaker sales/ops info | P3 | missing |
| 26 | Menu modifiers | Menu items and sections | Variants, modifiers, add-ons, availability schedules | Order flexibility limited | P3 | missing |
| 27 | Multi-property reporting | Property selector | No consolidated organization-wide financial report | Group operators underserved | P2 | partial |
| 28 | Payment gateways | Manual payment methods only | No card gateway integration | Card capture is manual | P4 | missing |
| 29 | Channel manager / OTA | Reservation sources field | No OTA/channel integration | Manual inventory management | P4 | missing |
| 30 | Loyalty / CRM marketing | Guest profiles | No loyalty engine or campaigns | Growth features absent | P4 | missing |

## Notes on the decisions

- **POS → Finance (P0)** needs an account-mapping decision (which revenue,
  tax, cash and card-clearing accounts). The GL already supports balanced
  journals and period control; the mapping should be tenant settings, not
  hardcoded account codes. Documented rather than guessed.
- **PMS → Housekeeping (P0)** is a pure wiring change once the checkout
  transaction is touched; it needs a task-type decision (checkout clean vs
  stayover).
- Sub-tenants are not modeled: the existing organization/property/department
  hierarchy is the business scope (documented in the README).

## Execution order

1. P0: POS → Finance mapping, PMS → Housekeeping automation.
2. P1: front desk workspace, guest 360, approval inbox, property management,
   finance reports, full-stack E2E.
3. P2: restaurant/procurement/laundry/HR/inventory workspaces.
4. P3/P4: search, reporting center, dashboards, modifiers, gateways, OTA,
   loyalty.
