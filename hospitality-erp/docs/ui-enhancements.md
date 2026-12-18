# UI Enhancements - Status

Tracking of the 100 proposed UI enhancements. Legend: **Done**, **Partial**, **N/A** (not applicable after the sidebar redesign or provided natively), **Open**.

Last updated: 2026-12-18.

## A. Foundations and design system

| # | Item | Status |
|---:|---|---|
| 1 | Design tokens in the Tailwind config | Done |
| 2 | Shared `Page` / `PageHeader` / `Section` | Done |
| 3 | `Select`, `Checkbox`, `Textarea`, `Badge` primitives | Done |
| 4 | Status badge with semantic colors | Done |
| 5 | Shared money formatter | Done |
| 6 | Shared date/time formatter | Done |
| 7 | Skeleton loaders | Done |
| 8 | Empty-state component | Done |
| 9 | Error-state component with retry | Done |
| 10 | Toast notifications | Done |
| 11 | Confirmation dialog for destructive actions | Done |
| 12 | Modal primitive (focus trap) | Done |
| 13 | Tooltip primitive | Done |
| 14 | One icon set (lucide) | Done |
| 15 | Dark mode with persisted preference | Done |

## B. Navigation and information architecture

| # | Item | Status |
|---:|---|---|
| 16 | Grouped persistent sidebar | Done |
| 17 | Mobile drawer navigation | Done |
| 18 | Breadcrumbs | Done |
| 19 | Synced page titles | Done |
| 20 | Permission-aware navigation | Done |
| 21 | Command palette (Ctrl/Cmd+K) | Done |
| 22 | Property switcher in the header | Done |
| 23 | Tenant badges and account menu | Done |
| 24 | Deep-linkable views (hash routing) | Done |
| 25 | 404 page | Done |
| 26 | 403 permission-denied page | Done |
| 27 | Route progress bar | Done |
| 28 | Keyboard shortcuts help | Done |
| 29 | Recently visited pages | Done |
| 30 | Pinned pages | Done |

## C. Forms

| # | Item | Status |
|---:|---|---|
| 31 | Unified field component | Done |
| 32 | Inline validation messages | Done |
| 33 | Busy state on submit buttons | Done |
| 34 | Disable submit until valid | Done (reservation form) |
| 35 | Unsaved-changes guard | Done (beforeunload) |
| 36 | Autosave drafts | Done (reservation form) |
| 37 | Searchable combobox | Done |
| 38 | Copy-to-clipboard for ids | Done |
| 39 | Paste-friendly UUID inputs with feedback | Done (`UuidInput`, adopted in Finance) |
| 40 | Date-range presets | Done (reports) |
| 41 | Numeric input hints/formatting | Done (`inputMode` + amount normalization on submit) |
| 42 | Password visibility toggle | Done |
| 43 | Remember tenant code | Done |
| 44 | Clearer login errors | Done |
| 45 | Multi-line order entry | Done |

## D. Tables and data

| # | Item | Status |
|---:|---|---|
| 46 | Sortable columns | Done |
| 47 | Pagination controls | Done |
| 48 | Search | Done (client-side) |
| 49 | Filter chips | Done |
| 50 | Saved filters | Done (search persisted) |
| 51 | Column visibility | Done |
| 52 | Sticky table header | Done |
| 53 | Row selection and bulk actions | Done |
| 54 | CSV export | Done |
| 55 | Clickable rows | Done |
| 56 | Detail drawer | Done (reservation) |
| 57 | Virtualized long lists | N/A (pagination) |
| 58 | Responsive tables to cards | Done |
| 59 | Skeleton rows | Done |
| 60 | "No results" vs "no data yet" | Done |

## E. Feedback and workflow polish

| # | Item | Status |
|---:|---|---|
| 61 | Optimistic payment updates | Done |
| 62 | Retry with backoff | Done |
| 63 | Session-expiry warning | Done |
| 64 | Clear message when the session is rejected | Done |
| 65 | Offline banner | Done |
| 66 | Global error boundary | Done |
| 67 | Per-page error boundary | Done |
| 68 | Human-readable API errors | Done |
| 69 | Success summaries after actions | Done (toast with the API message, e.g. 'Payment posted - balance 200.00') |
| 70 | Row-level errors | Partial (reservation drawer) |
| 71 | Double-submit protection | Done (every mutation button is disabled while pending) |
| 72 | Disable actions that cannot apply | Done (status actions) |
| 73 | State-machine-driven status buttons | Done |
| 74 | Timelines (reservation history) | Done |
| 75 | Print-friendly folio | Done |

## F. Accessibility

| # | Item | Status |
|---:|---|---|
| 76 | Labels on inputs | Done |
| 77 | Focus-visible rings | Done |
| 78 | Skip-to-content link | Done |
| 79 | ARIA roles for tables/dialogs/status | Done |
| 80 | Live-region announcements | Done (toasts) |
| 81 | AA contrast pass | Done (WCAG ratios asserted in tests) |
| 82 | Status by icon + text | Done |
| 83 | Keyboard-navigable menus and dialogs | Done |
| 84 | Respect reduced motion | Done |
| 85 | axe-core checks in tests | Done (login page) |

## G. Mobile and responsive

| # | Item | Status |
|---:|---|---|
| 86 | Responsive layout | Done |
| 87 | Touch-sized controls (44px) | Done |
| 88 | Sticky primary action bar | Done |
| 89 | Swipeable tab bar | N/A (sidebar navigation) |
| 90 | Mobile-friendly date inputs | N/A (native date inputs) |

## H. Quality, performance and tests

| # | Item | Status |
|---:|---|---|
| 91 | Generated typed API client | Done |
| 92 | MSW mocks from OpenAPI | Done |
| 93 | Component tests for every page | Done |
| 94 | Visual regression | Done (Playwright pixel snapshots of Storybook stories) |
| 95 | Route-level code splitting | Done |
| 96 | Lazy-load heavy pages | Done |
| 97 | Prefetch on hover/focus | Done |
| 98 | Bundle-size budget in CI | Done |
| 99 | ESLint jsx-a11y + Prettier in CI | Done |
| 100 | Storybook for primitives | Done |

## Summary

| Status | Count |
|---|---:|
| Done | 96 |
| Partial | 1 |
| N/A | 3 |
| Open | 0 |

The last partial (#70 row-level errors) is cosmetic polish: action errors appear in the reservation drawer and above the form, not inside individual table rows.
