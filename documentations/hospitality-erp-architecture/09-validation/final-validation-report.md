# Final Validation Report

**Document ID:** VAL-01
**Date:** 2026-12-16
**Status:** Package validation complete. Decision-bound items remain open by design.
**Validator:** `scripts/validate-documentation.py`

---

## 1. Scope of this report

This report validates the documentation package only: diagram sources, exports, Draw.io companions and inventory consistency. It does not claim that any application, database, API or deployment exists. The blueprint contains logical models and diagrams; no runtime code was built or tested.

---

## 2. Package summary

| Group | Description | Planned | Sources | SVG | PNG | PDF |
|---|---|---:|---:|---:|---:|---:|
| A | System architecture | 10 | 10 | 10 | 10 | 10 |
| B | UML class | 17 | 17 | 17 | 17 | 17 |
| C | Database ERD | 15 | 15 | 15 | 15 | 15 |
| D | UML sequence | 34 | 34 | 34 | 34 | 34 |
| E | UML activity | 15 | 15 | 15 | 15 | 15 |
| F | UML state machine | 15 | 15 | 15 | 15 | 15 |
| G | Security and data flow | 10 | 10 | 10 | 10 | 10 |
| H | Business process and financial | 10 | 10 | 10 | 10 | 10 |
| **Total** | | **126** | **126** | **126** | **126** | **126** |

Draw.io editable companions: **5** (A02, A10, G04, G10, H09), matching the proposed R-16 set.

Database logical models: DB-00 through DB-15, covering C01–C15.

---

## 3. Validation checks and actual results

### 3.1 Package validator

Command:

```
python3 scripts/validate-documentation.py
```

Actual output:

```
Sources: 126
Groups:  A=10  B=17  C=15  D=34  E=15  F=15  G=10  H=10
Exports: svg=126  png=126  pdf=126
Draw.io companions: 5
Data dictionary entities: 200

All documentation checks passed.
```

The validator checks: non-empty sources with recognized headers, unique and well-formed IDs, planned group counts, SVG/PNG/PDF presence, orphan exports, inventory listings, Draw.io XML validity, and data dictionary completeness against the logical models.

### 3.2 Rendering

Every source was rendered with `scripts/render-diagrams/render_all.py`; Mermaid runs with `@mermaid-js/mermaid-cli@11.12.0` and `PUPPETEER_EXECUTABLE_PATH=/usr/bin/google-chrome`, PlantUML with `scripts/render-diagrams/plantuml.jar`. Each step's actual output was recorded in `09-validation/render-log.md` and in the step report. Final state: 0 failed renders for the completed set.

### 3.3 PDF exports

Command: `python3 scripts/render-diagrams/export_pdfs.py`

Actual output: `Exported: 126  Failed: 0`

Page check across all files: `126` PDFs, `non-single-page PDFs: 0`. Page sizes match the SVG viewBox dimensions (spot-checked with `pdfinfo`).

### 3.4 Draw.io companions

Each file was parsed with `xml.etree.ElementTree.parse` and is rooted at `mxfile`. All five passed.

### 3.5 Source corrections made during the work

The following were found by checking sources against the logical models and corrected before their successful render:

- B11 refund cardinalities (`payment_id`/`deposit_id` optional).
- B12 missing menu-item → order-line, order-line → ticket-line and folio → charge-request links.
- B13 revision items linked to `menu_item_id`, not `meal_package_item_id`.
- B14 cost layer `receipt_movement_id` and reorder-rule warehouse scope.
- D18 and D21 Mermaid parse errors caused by semicolons inside `Note` statements.
- C11, C12 and C13 inventory table rows malformed during editing and repaired.

---

## 4. Open decision-bound items

These are not validation failures. They are items the blueprint deliberately leaves marked until the owner decides.

| ID | Item | Status | Where marked |
|---|---|---|---|
| R-11 | Session strategy (server-side sessions + short-lived tokens) | **Confirmed** (2026-12-17) | `identity.user_session` is the session design; G02 rendered |
| R-12 | Per-property/per-department roles | **Confirmed** (2026-12-17) | `identity.scoped_role_assignment` activated; G03 and B05 re-rendered |
| R-16 | Draw.io companion set | **Confirmed** (2026-12-17) | Five files created |
| R-17 | API prefix `/api/v1` | **Confirmed** (2026-12-17) | API catalog uses the prefix |
| R-18 | Async reporting read models via outbox | **Confirmed** (2026-12-17) | Reports documented as derived only |
| A-01 | Documentation language is English | **Confirmed** (2026-12-17) | `assumptions.md` |
| A-02 | Greenfield, no data migration | **Confirmed** (2026-12-17) | `assumptions.md` |
| A-04 | Property-to-legal-entity mapping default | **Confirmed** (2026-12-17) | `assumptions.md` |
| A-09 | Report aggregation levels | **Confirmed** (2026-12-17) | `assumptions.md` |

---

## 5. Repository note

The workspace is a GitHub-backed Git repository. The owner now requires commits and pushes for implementation work (R-24, 2026-12-17), superseding R-19.

---

## 6. Conclusion

**PASS** for the documentation package: 126/126 sources have SVG, PNG and PDF exports, five Draw.io companions are valid, and the inventory matches the sources. Remaining items are decision-bound, not defects.
