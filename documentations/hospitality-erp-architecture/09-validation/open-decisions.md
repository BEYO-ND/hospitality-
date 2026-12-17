# Open Decisions Review

**Document ID:** VAL-05
**Updated:** 2026-12-17
**Status:** No open decisions. R-11, R-12, R-16, R-17 and R-18 and assumptions A-01, A-02, A-04, A-09 were confirmed on 2026-12-17; **R-23 was resolved on 2026-12-18 with the letter taxonomy**.

---

## 1. Decision record

| ID | Decision | Result | Applied to |
|---|---|---|---|
| R-11 | Session strategy | **Confirmed:** server-side sessions plus short-lived access tokens | `requirements-register.md`, `assumptions.md` (P-01), DB-03 `identity.user_session`, G02 re-rendered |
| R-12 | Per-property/per-department roles | **Confirmed:** scoped role assignments |
| R-23 | Module-code taxonomy | **Confirmed:** letter taxonomy (A–N) | `requirements-register.md`, `assumptions.md` (P-02), DB-03 `identity.scoped_role_assignment`, G03 and B05 re-rendered |
| R-16 | Draw.io companion set | **Confirmed:** A02, A10, G04, G10, H09 | `requirements-register.md`, `assumptions.md` (P-05) |
| R-17 | API versioning prefix | **Confirmed:** `/api/v1` | `requirements-register.md`, `06-api/api-overview.md`, `06-api/endpoint-catalog.md` |
| R-18 | Async reporting read models via outbox | **Confirmed** | `requirements-register.md`, logical models, `technology-stack.md`, `development-roadmap.md` |
| A-01 | English documentation | **Confirmed** | `assumptions.md` |
| A-02 | Greenfield, no data migration | **Confirmed** | `assumptions.md` |
| A-04 | Property-to-legal-entity mapping default | **Confirmed** | `assumptions.md` |
| A-09 | Report aggregation levels | **Confirmed** | `assumptions.md` |

## 2. Remaining

### R-23 — Module-code taxonomy (new finding, 2026-12-17)

- **Found during:** implementation of the platform catalog.
- **Problem:** DB-01 says `platform.module.code` maps to module IDs A–N, but permission codes use domain prefixes (`pms.reservation.create`) and `identity.permission.module_code` references `platform.module.code`. Both cannot be true without a mapping decision.
- **Recommendation:** keep the letters A–N as the module identity and store the letter in `permission.module_code`, or alternatively make the domain prefix the module code. The first matches DB-01's 14-module catalog; the second matches the permission naming.
- **Current state:** the FK `identity.permission.module_code → platform.module.code` is intentionally not created in migration `0007_platform_catalog`.
- **Reply:** **letter taxonomy** or **prefix taxonomy** to resolve it, then the FK is added and the affected documents updated.

Nothing else remains. The architecture is otherwise ready for final owner sign-off.
