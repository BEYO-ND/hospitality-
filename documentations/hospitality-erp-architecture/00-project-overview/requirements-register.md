# Requirements Register

**Document ID:** OV-05
**Purpose:** Single decision log for the whole architecture. Statuses are Confirmed, Proposed, Pending or Rejected. An assumption is never silently promoted to Confirmed.
**Update rule:** When a status changes, update this register, `business-requirements.md`, `assumptions.md`, `project-scope.md`, `glossary.md` and every affected diagram source, then re-render and revalidate those diagrams.

---

## 1. Decision log

| ID | Decision | Status | Detail / impact | Affected artifacts |
|---|---|---|---|---|
| R-01 | Independent Hospitality ERP | **Confirmed** | Greenfield; no reuse of any existing platform | OV-01, OV-02, README |
| R-02 | Tenant → Organizations → Legal entities → Properties → Departments | **Confirmed** | Parent-child organizations; explicit property-legal-entity mapping | B02, B03, C01, C02 |
| R-03 | Modular monolith first | **Confirmed** | No microservices without demonstrated need | A03, A04 |
| R-04 | Weighted-average costing first, FIFO later | **Confirmed** | Schema must not block future FIFO | C08, D16, E08, H07 |
| R-05 | No QR/RFID, no external laundry integration | **Confirmed (exclusion)** | Native laundry only | OV-01, B12, C10, D22–D24 |
| R-06 | Hybrid SaaS fees: base + property + modules + usage | **Confirmed** | SaaS billing separate from hotel billing | B01, C14, D31, E15 |
| R-07 | Currency model | **Confirmed** | **Single currency per tenant.** Amounts stored in tenant currency; no FX-rate tables; no external FX provider. Multi-currency with stored rates and external FX provider rejected for v1; may be revisited as a later migration. | OV-02 BR-ACC-10, OV-03, OV-01 §7, OV-04, C11, H09 |
| R-08 | Fiscal period calendar | **Confirmed** | **Fixed calendar year:** 1 January – 31 December, 12 monthly periods. No custom fiscal-year start and no 13-period templates in v1. | C11, D26, D32, E11, F13 |
| R-09 | Target tax jurisdictions | **Confirmed** | **Generic configurable tax framework only.** Tenant-defined tax codes, rates, effective dates and compound rules; no seeded jurisdiction templates, no country-specific assumptions. Rates are never hardcoded (BR-ACC-08). | C11, B13, D12, D13 |
| R-10 | Identity model | **Confirmed** | **Global users with tenant memberships.** One identity per email; a user may belong to multiple tenants, each membership carrying roles and property/department scope. `created_by` references the global user in the `identity` schema. | C03, D01, D05, G02, G03 |
| R-11 | Session strategy | **Confirmed** (2026-12-17) | Server-side sessions + short-lived access tokens; `identity.user_session` is the session design | D01, G02, G05, C03 |
| R-12 | Per-property / per-department role assignment | **Confirmed** (2026-12-17) | A user may hold different roles per property/department; `identity.scoped_role_assignment` is activated | C03, D05, G03, B05 |
| R-13 | Meaning of "confirmed" reservation | **Confirmed** | **Explicit lifecycle:** `tentative`, `confirmed`, `checked_in`, `checked_out`, `cancelled`, `no_show`. Overlap prevention applies only to `confirmed` and `checked_in`; `tentative` holds do not block and may expire. | C04, D06–D08, F01 |
| R-14 | Billable SaaS usage units | **Confirmed** | **Metered business events.** One `usage_record` per billable event (e.g. `reservation.confirmed`, `restaurant.order.completed`, `laundry.job.completed`), aggregated monthly by tenant, property and metric. Uses internal outbox events; no external metering service. | B01, C14, D31, E15 |
| R-15 | Hosting region / data residency | **Confirmed** | **Per-tenant region tag.** Tenant record carries a region code; deployment routes tenant data accordingly. Backup/DR must respect the tenant's region. No multi-region active-passive in v1. | A10, G10, C01 |
| R-16 | Five editable Draw.io diagrams (A02, A10, G04, G10, H09) | **Confirmed** (2026-12-17) | Bounds manual diagram effort; all five files exist and are XML-valid | A02, A10, G04, G10, H09 |
| R-17 | API versioning prefix `/api/v1` | **Confirmed** (2026-12-17) | Affects endpoint catalog | 06-api, G05 |
| R-18 | Async reporting read models via outbox | **Confirmed** (2026-12-17) | Reporting never writes operational tables | B17, A09, H10 |
| R-19 | Git repository for documentation | **Confirmed** | **No Git** — owner decision 2026-12-15 | README §6 |
| R-20 | Meal package version history | **Confirmed** | **Version history with editable current.** The current meal package may be edited in place; every change appends a revision row. Historical orders preserve the applied snapshot and may reference the revision current at ordering time. Immutable-once-ordered version rows are not required. | OV-02 BR-RES-02, OV-03 A-05, OV-04, DB-06, DB-07, B09, C07 |
| R-21 | Linen condition tracking | **Confirmed** | **Explicit condition states** on linen batches/job lines: `clean`, `used`, `soiled`, `damaged`, `missing`, `discarded`. No QR/RFID. Damage, missing and replacement records derive from state changes. | OV-02 BR-LAU-02/05, OV-03 A-06, OV-04, DB-08, DB-10, B12, C10, D22–D24 |
| R-22 | Outsourced laundry provider | **Confirmed** | **Native provider + optional supplier link.** `laundry.provider` holds service-specific data; nullable `supplier_id` → `procurement.supplier` supports AP/payment. No external laundry platform integration. | OV-02 BR-LAU-01/04, OV-03 A-07, OV-04, DB-09, DB-10, B12, C10, D23 |
| R-23 | Module-code taxonomy for `platform.module` and `identity.permission.module_code` | **Proposed** | Discovered during implementation: DB-01 says module codes map to module IDs A–N, while permission codes use domain prefixes such as `pms`. Decide whether `platform.module.code` holds the letters A–N (permission stores the letter) or the domain prefix (permission stores `pms`). The FK is not added until decided. | C01, C03, migration 0007 |
| R-24 | Version control for implementation work | **Confirmed** (2026-12-17) | Owner instruction: from this point every implementation step is committed and pushed to the existing GitHub repository. Supersedes R-19 for implementation work; R-19 remains the historical record for the documentation-only phase. | hospitality-erp workspace, documentations |

---

## 2. Resolution order

Questions are asked one at a time, in dependency order:

1. ✅ R-07 — Currency model → **resolved 2026-12-15**
2. ✅ R-08 — Fiscal period calendar → **resolved 2026-12-15**
3. ✅ R-09 — Target tax jurisdictions → **resolved 2026-12-15**
4. ✅ R-10 — Identity model → **resolved 2026-12-15**
5. ✅ R-13 — Confirmed reservation statuses → **resolved 2026-12-15**
6. ✅ R-14 — Billable SaaS usage units → **resolved 2026-12-15**
7. ✅ R-15 — Hosting region / data residency → **resolved 2026-12-15**
8. ✅ R-20 — Meal package version history → **resolved 2026-12-15**
9. ✅ R-21 — Linen condition tracking → **resolved 2026-12-15**
10. ✅ R-22 — Outsourced laundry provider → **resolved 2026-12-15**
11. ✅ R-11 — Session strategy → **resolved 2026-12-17** (confirmed)
12. ✅ R-16 — Draw.io companion set → **resolved 2026-12-17** (confirmed)
13. ✅ R-17 — API versioning prefix → **resolved 2026-12-17** (confirmed)
14. ✅ R-18 — Async reporting read models → **resolved 2026-12-17** (confirmed)
15. ✅ R-12 — Per-property/per-department roles → **resolved 2026-12-17** (confirmed)

All current proposals have been decided. Rejected-for-v1 items may be revisited only through a new decision entry.

---

## 3. Rules

- Pending decisions block the diagrams listed in the impact column; do not draw those entities as if resolved.
- Rejected-for-v1 items may be revisited, but only by a new decision entry that supersedes the old one.
- Every resolved decision must name the date and the documents changed.
