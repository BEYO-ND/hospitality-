# ADR 0006 - Module-code taxonomy

**Status:** Proposed (blueprint decision R-23, open)

## Context
`identity.permission.module_code` is meant to reference `platform.module.code`. The blueprint describes the module catalog as the 14 business modules A-N, while permission codes use domain prefixes (`pms.reservation.create`, `identity.role.read`). The two are not the same: for example `operations` permissions may belong to K (housekeeping) or L (maintenance).

## Options
1. **Letter taxonomy** - `platform.module.code` is A-N; each permission stores the owning module letter. Keeps the commercial catalog exact, but every permission must be assigned a letter and existing rows migrated.
2. **Prefix taxonomy** - `platform.module.code` is the domain prefix; the catalog grows beyond 14 rows. Simple for permissions, but changes the commercial module catalog.
3. **No FK** - keep `module_code` as a documented namespace validated by the application. No migration, but the logical model's FK is not implemented.

## Current state
The FK is intentionally not created. `platform.module` exists, and permission rows keep their domain prefix. The decision belongs to the owner; see `documentations/hospitality-erp-architecture/09-validation/open-decisions.md`.
