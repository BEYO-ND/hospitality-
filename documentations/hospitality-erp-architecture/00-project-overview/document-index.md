# Document Index

**Document ID:** OV-06
**Purpose:** Master list of every deliverable in this documentation package. Paths are links relative to this file.

---

## 1. Project overview (`00-project-overview/`)

| ID | Document | File |
|---|---|---|
| OV-01 | Project scope | [project-scope.md](project-scope.md) |
| OV-02 | Business requirements | [business-requirements.md](business-requirements.md) |
| OV-03 | Assumptions and proposals | [assumptions.md](assumptions.md) |
| OV-04 | Glossary | [glossary.md](glossary.md) |
| OV-05 | Requirements and decision register | [requirements-register.md](requirements-register.md) |
| OV-06 | Document index | this file |

## 2. Architecture diagrams (`01-architecture/` … `05-security/`)

| Group | Content | Count | Inventory |
|---|---|---:|---|
| A | System architecture (Mermaid) | 10 | [diagram-inventory.md](../09-validation/diagram-inventory.md) |
| B | UML class (PlantUML) | 17 | same |
| C | Database ERD (Mermaid) | 15 | same |
| D | UML sequence (Mermaid) | 34 | same |
| E | UML activity (PlantUML) | 15 | same |
| F | UML state machines (PlantUML) | 15 | same |
| G | Security and data flow (Mermaid) | 10 | same |
| H | Business process and financial (Mermaid) | 10 | same |

Every source has SVG, PNG and PDF exports in `10-exports/`. Five Draw.io companions are in `10-exports/drawio/`.

## 3. Database documentation (`03-database/`)

| ID | Document | File |
|---|---|---|
| DB-00 | Database conventions | [00-database-conventions.md](../03-database/schema-definitions/00-database-conventions.md) |
| DB-01 | Platform and tenancy | [platform-tenancy.md](../03-database/schema-definitions/platform-tenancy.md) |
| DB-02 | Organization and property | [organization-property.md](../03-database/schema-definitions/organization-property.md) |
| DB-03 | Identity and access | [identity-access.md](../03-database/schema-definitions/identity-access.md) |
| DB-04 | PMS core | [pms.md](../03-database/schema-definitions/pms.md) |
| DB-05 | Guests and folios | [guests-folios.md](../03-database/schema-definitions/guests-folios.md) |
| DB-06 | Restaurant and POS | [restaurant-pos.md](../03-database/schema-definitions/restaurant-pos.md) |
| DB-07 | Meal packages and recipes | [meal-packages-recipes.md](../03-database/schema-definitions/meal-packages-recipes.md) |
| DB-08 | Inventory | [inventory.md](../03-database/schema-definitions/inventory.md) |
| DB-09 | Procurement and suppliers | [procurement-suppliers.md](../03-database/schema-definitions/procurement-suppliers.md) |
| DB-10 | Laundry | [laundry.md](../03-database/schema-definitions/laundry.md) |
| DB-11 | Finance and accounting | [finance.md](../03-database/schema-definitions/finance.md) |
| DB-12 | Human resources | [hr.md](../03-database/schema-definitions/hr.md) |
| DB-13 | Housekeeping and maintenance | [operations.md](../03-database/schema-definitions/operations.md) |
| DB-14 | SaaS billing | [billing.md](../03-database/schema-definitions/billing.md) |
| DB-15 | Integrations, notifications and audit | [integrations.md](../03-database/schema-definitions/integrations.md) |
| DD-00 | Data dictionary index (200 entity files) | [data-dictionary/README.md](../03-database/data-dictionary/README.md) |
| DD-01 | Constraint catalog | [constraint-catalog.md](../03-database/constraints/constraint-catalog.md) |
| DD-02 | Index catalog | [index-catalog.md](../03-database/indexes/index-catalog.md) |

## 4. API (`06-api/`)

| ID | Document | File |
|---|---|---|
| API-00 | API overview and conventions | [api-overview.md](../06-api/api-overview.md) |
| API-01 | Endpoint catalog (blueprint index) | [endpoint-catalog.md](../06-api/endpoint-catalog.md) |
| API-02 | Event catalog | [event-catalog.md](../06-api/event-catalog.md) |

## 5. Technology (`07-technology/`)

| ID | Document | File |
|---|---|---|
| TECH-01 | Technology stack | [technology-stack.md](../07-technology/technology-stack.md) |
| TECH-02 | Infrastructure | [infrastructure.md](../07-technology/infrastructure.md) |
| TECH-03 | Verified development environment | [development-environment.md](../07-technology/development-environment.md) |

## 6. Development (`08-development/`)

| ID | Document | File |
|---|---|---|
| DEV-01 | Development roadmap (14 phases) | [development-roadmap.md](../08-development/development-roadmap.md) |

## 7. Validation (`09-validation/`)

| ID | Document | File |
|---|---|---|
| VAL-01 | Final validation report | [final-validation-report.md](../09-validation/final-validation-report.md) |
| VAL-02 | Diagram inventory | [diagram-inventory.md](../09-validation/diagram-inventory.md) |
| VAL-04 | Architecture review summary | [architecture-review.md](../09-validation/architecture-review.md) |
| VAL-05 | Open decisions review | [open-decisions.md](../09-validation/open-decisions.md) |
| — | Render log (actual render results) | [render-log.md](../09-validation/render-log.md) |

VAL-03 is not assigned; the render log is an operational record rather than a formal report.

## 8. Scripts (`scripts/`)

| Script | Purpose |
|---|---|
| [render_all.py](../scripts/render-diagrams/render_all.py) | Render every source to SVG/PNG |
| [export_pdfs.py](../scripts/render-diagrams/export_pdfs.py) | Export every SVG to PDF |
| [generate_data_dictionary.py](../scripts/generate-documentation/generate_data_dictionary.py) | Regenerate the per-entity data dictionary |
| [generate_constraint_index_catalogs.py](../scripts/generate-documentation/generate_constraint_index_catalogs.py) | Regenerate the constraint and index catalogs |
| [validate-documentation.py](../scripts/validate-documentation.py) | Validate sources, exports, IDs, inventory, data dictionary and links |

## 9. Exports (`10-exports/`)

| Folder | Content |
|---|---|
| `svg/` | 126 primary exports |
| `png/` | 126 previews |
| `pdf/` | 126 final PDFs |
| `drawio/` | 5 editable companions (A02, A10, G04, G10, H09) |
