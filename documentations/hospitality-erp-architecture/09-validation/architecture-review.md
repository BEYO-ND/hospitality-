# Architecture Review Summary

**Document ID:** VAL-04
**Date:** 2026-12-16
**Status:** For owner review and sign-off. Open decisions remain proposed.

---

## 1. What this blueprint is

A complete technical blueprint for an independent, multi-tenant Hospitality Management ERP delivered as a modular monolith. It contains logical data models, architecture diagrams and business-process views. It contains no application code, database DDL, API implementation or deployment configuration.

Package validated: 126 diagram sources with SVG, PNG and PDF exports, 5 Draw.io companions. See `final-validation-report.md`.

---

## 2. Architecture in one view

| Layer | Design |
|---|---|
| Tenancy | Tenant root → Organizations (parent-child) → Legal Entities → Properties → Departments; explicit effective-dated property↔legal-entity mapping |
| Identity | Global users (one per email) with tenant memberships; roles tenant-local; platform administration is separate |
| Isolation | `tenant_id` on tenant-owned rows, composite tenant-aware FKs, PostgreSQL RLS plus application authorization; context always server-derived |
| Modularity | Modular monolith grouped A–N; module C owns identity; Finance owns the ledger; Inventory owns stock; Operations owns room status |
| Integration | Approved interfaces and domain events through a transactional outbox with idempotent consumers |
| Billing | SaaS billing is a separate ledger from hotel guest billing and operational accounting |
| Accounting | Books, calendar periods, balanced journals, reversal corrections, AP/AR, banking, assets, intercompany and consolidation |
| Currency | One currency per tenant; no FX tables or provider (R-07) |
| Tax | Generic tenant-defined tax codes, rules and compound components; no seeded jurisdictions (R-09) |
| Region | Per-tenant region tag (R-15) |

---

## 3. Deliverable coverage

| Area | Deliverable | Status |
|---|---|---|
| Architecture | A01–A10 | ✅ 10/10 exported |
| Logical database model | DB-00–DB-15 (C01–C15) | ✅ Complete |
| Database ERDs | C01–C15 | ✅ 15/15 exported |
| UML class | B01–B17 | ✅ 17/17 exported |
| UML sequence | D01–D34 | ✅ 34/34 exported |
| UML activity | E01–E15 | ✅ 15/15 exported |
| UML state machines | F01–F15 | ✅ 15/15 exported |
| Security and data flow | G01–G10 | ✅ 10/10 exported |
| Business process and financial | H01–H10 | ✅ 10/10 exported |
| Editable Draw.io | A02, A10, G04, G10, H09 | ✅ 5/5 valid XML |
| API catalog | `06-api/` | ✅ Written (blueprint index; OpenAPI schema at implementation) |
| Development roadmap | `08-development/` | ✅ Written (`development-roadmap.md`, 14 phases) |
| Data dictionary files | `03-database/data-dictionary/` | ✅ Generated: 200 entity files + index |

---

## 4. Boundaries and non-goals (confirmed)

- No reuse of laundry/hospitality software, code, database, API, deployment or authentication.
- No QR/RFID (R-05, R-21).
- No external laundry platform integration; native laundry with an optional provider record (R-22).
- No third-party business integration unless explicitly requested; payment processor, bank, email/SMS and object storage are technical infrastructure only.
- No microservices before a demonstrated need (R-03).
- No FX or multi-currency (R-07).
- No hardcoded tax jurisdictions (R-09).
- No external identity provider.
- No payment gateway or bank feed integration in the model.
- Commits and pushes are required for implementation work (R-24, 2026-12-17); R-19 applied only to the documentation-only phase.

---

## 5. Open decisions

| ID | Item | Status | Effect if changed |
|---|---|---|---|
| R-11 | Server-side sessions + short-lived tokens | **Confirmed** (2026-12-17) | Activated in `identity.user_session`; G02 updated |
| R-12 | Per-property/per-department roles | **Confirmed** (2026-12-17) | Activated in `identity.scoped_role_assignment`; G03 and B05 updated |
| R-16 | Draw.io set (A02, A10, G04, G10, H09) | **Confirmed** (2026-12-17) | Companion set changes |
| R-17 | API versioning prefix `/api/v1` | **Confirmed** (2026-12-17) | Applied in `06-api/` |
| R-18 | Async reporting read models via outbox | **Confirmed** (2026-12-17) | Applied across logical models |
| A-01 | Documentation language is English | **Confirmed** (2026-12-17) | Whole package may need translation |
| A-02 | Greenfield, no data migration | **Confirmed** (2026-12-17) | Adds migration/legacy schemas |
| A-04 | Property-to-legal-entity mapping default | **Confirmed** (2026-12-17) | Changes accounting ownership |
| A-09 | Report aggregation levels | **Confirmed** (2026-12-17) | Changes reporting read models |

---

## 6. Known gaps and risks

1. **Logical, not physical.** No DDL, migrations, RLS policies or indexes have been executed against a PostgreSQL instance.
2. **No runtime verification.** Nothing has been built or tested; the validation covers documentation sources and exports only.
3. **Capacity and performance unquantified.** No RPO/RTO, throughput or sizing figures are fixed.
4. **Deployment detail is high-level.** A10 covers the production shape; provider-specific configuration is out of scope.
5. **Pending decisions** in section 5 remain unresolved and are marked in the affected diagrams.

---

## 7. Sign-off checklist

- [x] 126/126 diagram sources rendered and exported (SVG, PNG, PDF).
- [x] Package validator passes with exit code 0.
- [x] Draw.io companions valid XML.
- [x] Logical models DB-00–DB-15 complete.
- [x] No unresolved hard blockers.
- [x] API catalog written (`06-api/`).
- [x] Development roadmap written (`08-development/development-roadmap.md`).
- [ ] Owner sign-off of the architecture.
- [x] R-12 decided (per-property/department roles, 2026-12-17).
- [x] R-11, R-16, R-17 and R-18 decided (2026-12-17).
- [x] A-01, A-02, A-04 and A-09 confirmed (2026-12-17).
