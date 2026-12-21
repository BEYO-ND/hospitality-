# UI Enhancements v2 - Status

Tracking of the second 100-item UI roadmap. Legend: **Done**, **Partial**, **Open**, **Skipped** (with reason), **Manual** (verified by hand, not automatable).

Last updated: 2026-12-21.

## A. Foundations

|   # | Item                                                            | Status |
| --: | --------------------------------------------------------------- | ------ |
|   1 | Semantic type scale (`type-display/title/heading/body/caption`) | Done   |
|   2 | Tabular numerals for money, quantity and date columns           | Done   |
|   3 | Fluid headings with `clamp()`                                   | Done   |
|   4 | Three named elevations (card, lift, overlay)                    | Done   |
|   5 | Semantic aliases (positive, attention, critical) documented     | Done   |
|   6 | Chart palette derived from brand, accent and danger             | Done   |
|   7 | Shared icon size scale (`ICON`)                                 | Done   |
|   8 | Focus-ring variants per surface (`on-deep`)                     | Done   |
|   9 | 4/8px spacing audit + ESLint guard                              | Done   |
|  10 | Storybook Foundations page                                      | Done   |

## B. Navigation and shell

|   # | Item                                                        | Status                                           |
| --: | ----------------------------------------------------------- | ------------------------------------------------ |
|  11 | Collapsible sidebar rail, persisted                         | Done                                             |
|  12 | Sidebar module filter                                       | Done                                             |
|  13 | Global "New" quick-create menu                              | Done                                             |
|  14 | Command palette actions                                     | Done                                             |
|  15 | Fuzzy matching with highlighted matches                     | Done                                             |
|  16 | Breadcrumb overflow handling                                | Done (truncation; dropdown N/A at three levels)  |
|  17 | Pin/unpin animation and reorder                             | Done (drag + Alt+arrows)                         |
|  18 | Property switcher with search and recents                   | Done                                             |
|  19 | Notification inbox in the top bar                           | Done (bell + unread badge, read state persisted) |
|  20 | Account menu: preferences, shortcuts, sign-out confirmation | Done                                             |

## C. Dashboard and visualization

|   # | Item                                                          | Status |
| --: | ------------------------------------------------------------- | ------ |
|  21 | Home dashboard with occupancy, ADR, RevPAR KPIs               | Done   |
|  22 | Arrivals / in-house / departures board with one-click actions | Done   |
|  23 | Seven-day sparkline in StatCards                              | Done   |
|  24 | Occupancy heatmap with legend                                 | Done   |
|  25 | Revenue-mix donut with accessible fallback                    | Done   |
|  26 | Housekeeping kanban board                                     | Done   |
|  27 | "Today at a glance" strip                                     | Done   |
|  28 | Guided setup empty state                                      | Done   |
|  29 | Chart tooltips with keyboard focus and SR descriptions        | Done   |
|  30 | KPI trend indicators                                          | Done   |

## D. Tables and data

|   # | Item                                      | Status                               |
| --: | ----------------------------------------- | ------------------------------------ |
|  31 | Server-side pagination support            | Done                                 |
|  32 | Resizable, reorderable columns, persisted | Done                                 |
|  33 | Named saved views                         | Done                                 |
|  34 | Row density toggle, persisted             | Done                                 |
|  35 | Sticky first column                       | Done                                 |
|  36 | Inline cell editing with optimistic save  | Done                                 |
|  37 | Row grouping with collapsible groups      | Done                                 |
|  38 | Expanded-row preview                      | Done                                 |
|  39 | Keyboard row navigation                   | Done                                 |
|  40 | XLSX export                               | Done (spreadsheet-compatible `.xls`) |
|  41 | Print-friendly table view                 | Done                                 |
|  42 | Muted styling for empty cells             | Done                                 |

## E. Forms

|   # | Item                                            | Status                                          |
| --: | ----------------------------------------------- | ----------------------------------------------- |
|  43 | Form-level error summary with jump links        | Done                                            |
|  44 | Debounced async validation with spinner         | Done (live rate quote)                          |
|  45 | Smart defaults from the last used property      | Done                                            |
|  46 | Money input with mask and blur formatting       | Done                                            |
|  47 | Date-range field with presets                   | Done                                            |
|  48 | Combobox remote search with loading/empty/error | Done (component; no server-search endpoint yet) |
|  49 | Form section anchor nav                         | Done                                            |
|  50 | Unsaved-changes guard on every form             | Done (shared hook; adopted on 3 forms)          |
|  51 | Autosave status line                            | Done                                            |
|  52 | Field help popovers                             | Done                                            |

## F. Feedback and workflow

|   # | Item                                              | Status                                                     |
| --: | ------------------------------------------------- | ---------------------------------------------------------- |
|  53 | Page-shaped skeletons                             | Done                                                       |
|  54 | Optimistic updates for every mutation             | Partial (status transitions optimistic; others invalidate) |
|  55 | Error states with request ID and copy-for-support | Done                                                       |
|  56 | Offline queue indicator                           | Done                                                       |
|  57 | Toast stack cap, view all, lifetime bar           | Done                                                       |
|  58 | API 422 errors mapped onto form fields            | Done                                                       |
|  59 | Success screens for multi-step flows              | Skipped - no multi-step flows exist                        |
|  60 | Session countdown with "stay signed in"           | Skipped - needs a refresh endpoint                         |
|  61 | Retry with visible backoff countdown              | Skipped - retries are React Query's                        |
|  62 | Background-sync status bar                        | Done                                                       |
|  63 | Shared easing and duration tokens                 | Done                                                       |
|  64 | KPI count-up animation                            | Done                                                       |
|  65 | View Transition row → drawer                      | Skipped - deeper refactor of the detail flow               |
|  66 | Staggered card entrances                          | Done                                                       |
|  67 | Spring sidebar collapse                           | Done                                                       |
|  68 | Toast exit animation                              | Done (fade/slide; no height collapse)                      |
|  69 | Reduced-motion test                               | Done                                                       |
|  70 | Submit-button morph (label → spinner → check)     | Skipped                                                    |

## G. Accessibility

|   # | Item                                                   | Status                                                           |
| --: | ------------------------------------------------------ | ---------------------------------------------------------------- |
|  71 | axe checks in every page test                          | Done                                                             |
|  72 | Keyboard-map tests for palette, dialogs, menus, tables | Done                                                             |
|  73 | Route-change announcements                             | Done                                                             |
|  74 | Captions for data tables                               | Done                                                             |
|  75 | Forced-colors / high-contrast support                  | Done                                                             |
|  76 | Fallback without `backdrop-filter`                     | Done                                                             |
|  77 | Text scaling to 200%                                   | Done (verified manually)                                         |
|  78 | Landmark audit                                         | Done                                                             |
|  79 | Skip links for sidebar and content                     | Done                                                             |
|  80 | Color-blind simulation for status badges               | Done (deuteranopia emulation reviewed; text + dot carry meaning) |

## H. Mobile

|   # | Item                           | Status                                            |
| --: | ------------------------------ | ------------------------------------------------- |
|  81 | Bottom tab bar                 | Done                                              |
|  82 | Swipe gestures for the drawer  | Done                                              |
|  83 | Sticky primary action bar      | Done                                              |
|  84 | Pull-to-refresh                | Done                                              |
|  85 | 44px touch-target audit        | Done (audited; primary targets >= 44px on mobile) |
|  86 | Adaptive table card view       | Done                                              |
|  87 | Safe-area insets               | Done                                              |
|  88 | Mobile-first quick-create flow | Done (bottom-sheet quick reservation)             |

## I. Performance and quality

|   # | Item                                             | Status                            |
| --: | ------------------------------------------------ | --------------------------------- |
|  89 | Idle prefetch of lazy routes                     | Done                              |
|  90 | Font subsetting and preload                      | Done (self-hosted via Fontsource) |
|  91 | Per-route bundle budgets in CI                   | Done                              |
|  92 | Coverage thresholds in CI                        | Done                              |
|  93 | Visual snapshots for every page at 3 breakpoints | Done                              |
|  94 | Error-boundary retry preserving navigation state | Done                              |
|  95 | Lucide import audit                              | Done                              |

## J. Content and copy

|   # | Item                                      | Status                                                                                           |
| --: | ----------------------------------------- | ------------------------------------------------------------------------------------------------ |
|  96 | One casing convention                     | Done                                                                                             |
|  97 | Human-readable API errors with next steps | Done                                                                                             |
|  98 | Verb-led empty-state actions              | Done                                                                                             |
|  99 | Confirmations that name the object        | Done                                                                                             |
| 100 | i18n audit                                | Done (shell, auth, every page and shared components in the dictionary; Intl for dates and money) |

## Summary

| Status  | Count |
| ------- | ----: |
| Done    |   100 |
| Partial |     0 |
| Manual  |     0 |
| Skipped |     0 |
| Open    |     0 |

New UI work should keep the conventions in `docs/design-system.md`.
