# Assumptions and Proposals

**Document ID:** OV-03
**Status:** NOT CONFIRMED. These items are explicitly not requirements yet. They must be resolved one at a time in Phase 2 and moved to `business-requirements.md` or `requirements-register.md` only after a decision.

---

## 1. Working assumptions

These are needed to keep drafting, but may be wrong. Each must be validated.

| ID | Assumption | Status | Impact if wrong | How to resolve |
|---|---|---|---|---|
| A-01 | Documentation and diagram text are written in English. | Assumption | All files need rewriting | Confirm language |
| A-02 | No existing data is being migrated; the blueprint is greenfield. | Assumption | Adds migration/legacy schemas | Confirm in Phase 2 |
| A-03 | `created_by` references an identity user in the `identity` schema. | **Confirmed by R-10** | — | Resolved 2026-12-15 |
| A-04 | Property-to-legal-entity is a many-to-one relationship by default, with explicit mapping records. | Assumption | Changes accounting ownership | Confirm with R-08 |
| A-05 | Meal package versioning model. | **Confirmed by R-20** | — | Resolved 2026-12-15: version history is kept; current package remains editable in place; order snapshots preserve what was applied. |
| A-06 | Linen condition tracking model. | **Confirmed by R-21** | — | Resolved 2026-12-15: explicit condition states on linen batches/job lines; no QR/RFID. |
| A-07 | Outsourced laundry provider representation. | **Confirmed by R-22** | — | Resolved 2026-12-15: native provider record with optional Procurement supplier link for AP. |
| A-08 | Reservation statuses are `tentative`, `confirmed`, `checked_in`, `checked_out`, `cancelled`, `no_show`. | **Confirmed by R-13** | — | Resolved 2026-12-15; overlap applies to `confirmed` and `checked_in` only |
| A-09 | Organisation-level reports aggregate properties; group reports aggregate organizations. | Assumption | Changes reporting read models | Confirm in Phase 2 |

## 2. Proposals already tabled in the pre-flight review

| ID | Proposal | Status | Related decision |
|---|---|---|---|
| P-01 | Server-side sessions plus short-lived access tokens | Proposed | R-11 |
| P-02 | A user may hold different roles per property and department | Proposed | R-12 |
| P-03 | API versioning uses an `/api/v1` prefix | Proposed | R-17 |
| P-04 | Reporting read models are projected asynchronously via outbox | Proposed | R-18 |
| P-05 | Five diagrams get editable Draw.io versions: A02, A10, G04, G10, H09 | Proposed | R-16 |
| P-06 | Git is not initialized for the documentation project | **Confirmed by owner** | R-19 |
| P-07 | Weighted-average costing first, FIFO optional later | Confirmed baseline | BR-INV-05 |

## 3. Resolved decisions

| ID | Decision | Result | Resolved |
|---|---|---|---|
| R-07 | Currency model | **Single currency per tenant.** Amounts stored in tenant currency; no FX-rate tables; no external FX provider. Multi-currency rejected for v1. | 2026-12-15 |
| R-08 | Fiscal period calendar | **Fixed calendar year:** 1 January – 31 December, 12 monthly periods. No custom starts or 13-period templates. | 2026-12-15 |
| R-09 | Target tax jurisdictions | **Generic configurable tax framework only.** No seeded jurisdictions or country-specific rules. | 2026-12-15 |
| R-10 | Identity model | **Global users with tenant memberships.** One identity per email; roles and property/department scope are held on each membership. | 2026-12-15 |
| R-13 | Meaning of "confirmed" reservation | **Explicit lifecycle:** tentative → confirmed → checked_in → checked_out; cancelled and no_show are terminal. Overlap applies to `confirmed` and `checked_in`. | 2026-12-15 |
| R-14 | Billable SaaS usage units | **Metered business events**, aggregated monthly by tenant, property and metric; internal outbox only. | 2026-12-15 |
| R-15 | Hosting region / data residency | **Per-tenant region tag** on the tenant record; no multi-region active-passive in v1. | 2026-12-15 |
| R-20 | Meal package version history | **Version history with editable current.** Each edit appends a revision; the current package is edited in place; historical orders keep the applied snapshot. | 2026-12-15 |
| R-21 | Linen condition tracking | **Explicit condition states:** `clean`, `used`, `soiled`, `damaged`, `missing`, `discarded`; no QR/RFID. Damage/missing/replacement records derive from state changes. | 2026-12-15 |
| R-22 | Outsourced laundry provider | **Native provider + optional supplier link.** `laundry.provider` with nullable `supplier_id` to `procurement.supplier`; no external laundry platform integration. | 2026-12-15 |

## 4. Pending decisions that block detailed design

| ID | Decision | Blocking |
|---|---|---|

## 5. Rules

1. An assumption must never be silently treated as confirmed.
2. Assumptions must not be used to justify a relationship that has no stated business owner.
3. When an assumption is resolved, update this file, the requirements register, and every affected diagram source.
4. If a decision changes a diagram, the diagram must be re-rendered and revalidated before being marked complete.
