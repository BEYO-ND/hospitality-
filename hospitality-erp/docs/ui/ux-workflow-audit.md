# UX Workflow Audit

Scope: `hospitality-erp/frontend` (React SPA with hash routing).

## 1. Common user workflows

| Workflow | Current behavior | Gap |
| --- | --- | --- |
| Sign in / sign out | Login screen when unauthenticated; account menu with sign-out confirmation | None blocking |
| Navigate | Sidebar (grouped, permission-filtered), command palette (Ctrl/Cmd+K), mobile drawer + bottom tabs | Sidebar collapse exists; rail mode with tooltips |
| Find a record | Global search (command palette fuzzy search), breadcrumbs, recently visited / pinned lists | Search is fuzzy over nav ids and recent records |
| Create / edit a record | Quick-create actions, forms with validation, unsaved-changes guard, submit pending states | Forms adopt shared primitives and validation feedback |
| Data tables | Search, filters, sorting, pagination, row actions, selection, bulk actions | Covered by shared DataTable |
| Feedback | Toasts, inline errors, error states with retry, offline banner, session-expiry dialog | Implemented |
| Theme | Toggle in account menu, persisted; no flash (theme applied before paint) | Implemented |

## 2. Unnecessary clicks / friction

- Multi-step guidance is embedded in empty states (next-step actions instead of "create new").
- Quick actions exist for frequent operations (new reservation/guest/order/invoice, website requests, integrations).
- Row → drawer navigation avoids extra clicks for record details.
- Debounced search inputs avoid request flooding; search requests are debounced where async.

## 3. Confusing navigation

- Nav groups are permission-filtered and labels are human-readable.
- Mobile bottom tab bar is a subset of the sidebar for the four most common views.

## 4. Complicated forms

- Shared `Field` with label/hint/error, `FormErrorSummary`, inline validation messages, busy submit buttons.
- Money/date inputs have masks, presets and helpers.

## 5. Missing feedback

- Loading: page skeletons, spinner on submit, pending states on buttons/tables.
- Errors: network/server/permission/404/403/empty states with retry where appropriate.

## 6. Prioritized improvements (severity)

| Priority | Item | Status |
| --- | --- | --- |
| High | Add keyboard navigation tests for palette, dialogs, menus, tables | Done (tracked in ui-enhancements-v2) |
| High | Ensure every route has an accessible name and breadcrumb | Done |
| Medium | Reduce toast overload (stack cap, lifetime) | Done |
| Medium | Show result counts for searches/filters | Done (tracked) |
| Low | Consider row → drawer vs row → route for detail navigation | Skipped (deeper refactor; detail views are query-param sub-views) |

## 7. Conclusion

No blocking UX defects; improvements are tracked in `hospitality-erp/docs/ui-enhancements-v2.md` and implemented incrementally.
