# ADR 0006 - Module-code taxonomy

**Status:** Accepted (2026-12-18) - option 1, letter taxonomy

## Context
`identity.permission.module_code` is meant to reference `platform.module.code`. The blueprint describes the module catalog as the 14 business modules A-N, while permission codes use domain prefixes (`pms.reservation.create`, `identity.role.read`). The two are not the same: for example `operations` permissions may belong to K (housekeeping) or L (maintenance).

## Options
1. **Letter taxonomy** - `platform.module.code` is A-N; each permission stores the owning module letter. Keeps the commercial catalog exact, but every permission must be assigned a letter and existing rows migrated.
2. **Prefix taxonomy** - `platform.module.code` is the domain prefix; the catalog grows beyond 14 rows. Simple for permissions, but changes the commercial module catalog.
3. **No FK** - keep `module_code` as a documented namespace validated by the application. No migration, but the logical model's FK is not implemented.

## Decision
Option 1, **letter taxonomy**. `platform.module.code` holds A-N and `identity.permission.module_code` stores the owning module letter. Permission codes keep their domain prefix; `app/services/modules.py` maps prefixes to letters (`operations` defaults to K, a specific permission may be assigned L). Migration `0038_module_taxonomy` seeds the 14 modules, migrates the permission rows and adds the FK.
