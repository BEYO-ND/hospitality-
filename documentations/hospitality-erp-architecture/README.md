# Hospitality Management ERP — Architecture & Documentation

**Status:** Phase 1 in progress — folder structure created. No architecture decisions, database model, diagrams or exports have been generated yet.

---

## 1. Project identity

This is a **completely independent** Hospitality Management ERP technical blueprint. It is designed from the ground up for hotels, villas, resorts, boutique hotels, hotel groups, multi-property organizations and independent hospitality businesses.

It is **not** derived from, and does **not** assume, any existing:

- laundry management software or Love Laundry-specific system,
- QR or RFID tracking implementation,
- source code, database, API, deployment or authentication system.

A **native hotel laundry module** (internal and outsourced) is part of this ERP. **No external laundry platform integration is included** unless explicitly requested later.

Confirmed exclusions: **no QR/RFID, no Love Laundry-specific logic, no external laundry integration.**

---

## 2. Architecture baseline

| Area | Baseline |
|---|---|
| Delivery model | Multi-tenant SaaS, modular monolith (no premature microservices) |
| Boundary hierarchy | Tenant → Organizations (parent-child) → Legal Entities → Properties → Departments |
| Backend | Python, FastAPI, SQLAlchemy 2, Pydantic, Alembic |
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query, Zustand, React Hook Form, Zod |
| Database | PostgreSQL, logical schemas, UUID PKs, `tenant_id`, RLS + application authorization |
| Communication | Internal service interfaces + domain events via transactional outbox; idempotent consumers |
| Accounting | Books, periods, balanced posted journals, reversal/adjustment corrections, intercompany eliminations, group consolidation |
| SaaS billing | Separate from hotel guest billing and operational accounting |
| Inventory | Weighted-average costing now; FIFO as an optional future method; immutable posted movements |
| Deployment | Docker, AWS, GitHub Actions, managed PostgreSQL, S3-compatible storage, monitoring/logging |

---

## 3. Diagram package (planned inventory)

| Group | Description | Count | Format |
|---|---|---:|---|
| A | System architecture | 10 | Mermaid (`.mmd`) |
| B | UML class diagrams | 17 | PlantUML (`.puml`) |
| C | Database ER diagrams | 15 | Mermaid (`.mmd`) |
| D | UML sequence diagrams | 34 | Mermaid (`.mmd`) |
| E | UML activity diagrams | 15 | PlantUML (`.puml`) |
| F | UML state machine diagrams | 15 | PlantUML (`.puml`) |
| G | Security and data flow | 10 | Mermaid (`.mmd`) |
| H | Business process and financial | 10 | Mermaid (`.mmd`) |
| — | Editable Draw.io versions of A02, A10, G04, G10, H09 | 5 | `.drawio` |

**Total: 126 diagram sources + 5 editable Draw.io files.**

Every diagram has a unique ID (`A01` … `H10`), a descriptive title, a short purpose statement, consistent module/entity names, correct cardinalities, and documented assumptions where information is not finalized.

---

## 4. Folder map

| Path | Contents |
|---|---|
| `00-project-overview/` | Scope, business requirements, requirements register, assumptions, glossary |
| `01-architecture/` | Group A source files and architecture notes |
| `02-uml/` | Groups B, D, E, F source files |
| `03-database/` | Group C sources, schema definitions, data dictionary, constraints, indexes |
| `04-business-processes/` | Process notes by business area |
| `05-security/` | Group G sources and security notes |
| `06-api/` | API overview, endpoint catalog, event catalog |
| `07-technology/` | Stack, infrastructure, development environment |
| `08-development/` | Roadmap, implementation phases, testing strategy |
| `09-validation/` | Validation report, diagram inventory, architecture review |
| `10-exports/` | `svg/`, `png/`, `pdf/`, `drawio/` — generated outputs only |
| `scripts/` | `render-diagrams/`, `validate-diagrams/`, `generate-documentation/` |

---

## 5. Source-of-truth rules

1. **One source file per diagram.** Sources live in their category folder (for example `02-uml/class-diagrams/B01-platform-and-saas.puml`).
2. **Exports are generated, never hand-edited.** Rendered files go only into `10-exports/`.
3. **No duplicate diagram trees.** Do not copy a source into another folder to "keep a backup".
4. **Names are stable.** Module names, entity names, API paths and event names used in a diagram must match the data dictionary and event catalog.
5. **No invented relationships.** Every relationship records its data owner, logic owner, cardinality, optionality, tenant boundary and whether it is a database FK or an API/event link.
6. **Decisions are explicit.** An assumption is never silently promoted to a confirmed requirement; see `00-project-overview/requirements-register.md` (created in Phase 2).

---

## 6. Toolchain

Locally installed and verified on this machine: Ubuntu 24.10 x86_64, Node 20.16.0, npm 9.2.0, Python 3.12.7, Git 2.45.2, OpenJDK 21.0.12.1, Graphviz 2.43.0, Pandoc 3.1.3.

| Tool | Role |
|---|---|
| Mermaid CLI (`@mermaid-js/mermaid-cli`) | Renders A, C, D, G, H Mermaid sources to SVG/PNG |
| PlantUML (`plantuml.jar` via `java -jar`) | Renders B, E, F UML sources to SVG/PNG |
| Graphviz (`dot`) | Supports PlantUML class diagram layout |
| Draw.io / diagrams.net | Manually editable versions of five diagrams |
| Python 3 | Validation, inventory and index generation scripts |
| Pandoc | Final PDF assembly |

**Not yet installed:** `@mermaid-js/mermaid-cli` and `plantuml.jar`. They will be installed in Phase 1, Step 9 — no OS packages are required.

**Git:** intentionally not initialized (confirmed decision R-19 in Phase 2).

---

## 7. Regenerating the documentation

> The scripts below are **planned**, not yet created. Exact commands will be written here when `scripts/` is implemented in Phase 1 Step 9 and Phase 8. Do not rely on them until the validation report shows a successful run.

```bash
# Planned — all commands run from this README's directory
python3 scripts/generate-documentation/generate_index.py     # rebuild diagram inventory
python3 scripts/render-diagrams/render_all.py               # render all sources to 10-exports/
python3 scripts/validate-diagrams/validate_all.py           # validate syntax, IDs, links, exports
pandoc README.md -o 10-exports/pdf/hospitality-erp-architecture.pdf
```

A successful validation must exit with code `0`. The real output is recorded in `09-validation/validation-report.md`; no result is claimed before the command actually succeeds.

---

## 8. Build order

1. Phase 1 — Preparation (current)
2. Phase 2 — Requirements finalization and decision register
3. Phase 3 — System architecture (A01–A10)
4. Phase 4 — Database design (logical model, then C01–C15)
5. Phase 5 — UML diagrams (B, D, E, F)
6. Phase 6 — Business process validation
7. Phase 7 — Security review
8. Phase 8 — Automated validation scripts and report
9. Phase 9 — Final exports and master README update
10. Development roadmap — only after the architecture is signed off

See `08-development/development-roadmap.md` (created later) for the 14 implementation phases.
