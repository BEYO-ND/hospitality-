# Diagram Inventory

**Document ID:** VAL-02
**Purpose:** Single index of diagram IDs, source files and export status. Regenerated/updated as each diagram is completed.
**Rule:** A diagram is "complete" only when its source renders successfully and both SVG and PNG exports exist.

---

## 1. Planned package

| Group | Description | Count | Format |
|---|---|---:|---|
| A | System architecture | 10 | Mermaid |
| B | UML class | 17 | PlantUML |
| C | Database ERD | 15 | Mermaid |
| D | UML sequence | 34 | Mermaid |
| E | UML activity | 15 | PlantUML |
| F | UML state machine | 15 | PlantUML |
| G | Security and data flow | 10 | Mermaid |
| H | Business process and financial | 10 | Mermaid |

Total: **126** diagram sources, plus 5 editable Draw.io files.

---

## 2. Completed diagrams

| ID | Title | Source | SVG | PNG | Status |
|---|---|---|---|---|---|
| A01 | Complete System Context Diagram | `01-architecture/system-context/A01-system-context.mmd` | ✅ | ✅ | rendered 2026-12-15 |
| A02 | High-Level System Architecture | `01-architecture/high-level-architecture/A02-high-level-architecture.mmd` | ✅ | ✅ | rendered 2026-12-15; editable `10-exports/drawio/A02-high-level-architecture.drawio` |
| A03 | Modular Monolith Architecture | `01-architecture/modular-architecture/A03-modular-monolith.mmd` | ✅ | ✅ | rendered 2026-12-15; corrected C ownership and re-rendered |
| A04 | Module Dependency Diagram | `01-architecture/modular-architecture/A04-module-dependency.mmd` | ✅ | ✅ | rendered 2026-12-15 |
| A05 | Tenant and Organization Hierarchy | `01-architecture/system-context/A05-tenant-organization-hierarchy.mmd` | ✅ | ✅ | rendered 2026-12-15 |
| A06 | Multi-Property Architecture | `01-architecture/multi-property-architecture/A06-multi-property.mmd` | ✅ | ✅ | rendered 2026-12-15 |
| A07 | User Access and Authorization Architecture | `01-architecture/system-context/A07-user-access-authorization.mmd` | ✅ | ✅ | rendered 2026-12-15; R-11/R-12 marked Proposed |
| A08 | External Integration Architecture | `01-architecture/integrations/A08-external-integration.mmd` | ✅ | ✅ | rendered 2026-12-15; R-05 exclusion shown |
| A09 | Event-Driven Communication Architecture | `01-architecture/integrations/A09-event-driven-communication.mmd` | ✅ | ✅ | rendered 2026-12-15; full event envelope shown |
| A10 | Production Deployment Architecture | `01-architecture/deployment/A10-production-deployment.mmd` | ✅ | ✅ | rendered 2026-12-15; editable `10-exports/drawio/A10-production-deployment.drawio` |

---

## 3. Remaining work

A02–A10, B01–B17, C01–C15, D01–D34, E01–E15, F01–F15, G01–G10, H01–H10, plus five Draw.io edits.
