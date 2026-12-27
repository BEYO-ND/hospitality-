# Component Inventory

Shared components live in three folders under `hospitality-erp/frontend/src/components/`.

## 1. `ui` primitives (`src/components/ui`)

| Component | File | Notes |
| --- | --- | --- |
| Button | `button.tsx` | Variants: default/primary, secondary, ghost, danger; loading/disabled support |
| SubmitButton | `submit-button.tsx` | Pending/success label morph for form actions |
| Input | `input.tsx` | Standard input with focus/disabled states |
| Textarea | `textarea.tsx` | Standard textarea |
| Select | `select.tsx` | Standard select |
| Checkbox | `checkbox.tsx` | Standard checkbox |
| Combobox | `combobox.tsx` | Searchable selection with loading/empty/error states |
| EntitySelect | `entity-select.tsx` | Entity picker used by forms |
| DateRangeField | `date-range-field.tsx` | Date range with presets |
| MoneyInput | `money-input.tsx` | Money formatting/mask input |
| Field | `field.tsx` | Label + hint + error wrapper |
| Badge / StatusBadge | `badge.tsx` | Semantic variants (default/success/warning/danger) |
| StatCard | `stat-card.tsx` | KPI metric card with trend/change |
| DataTable | `data-table.tsx` | Sorting, filtering, pagination, row actions, CSV/XLSX export, responsive card mode |
| Modal | `modal.tsx` | Focus trap, escape close, overlay |
| Drawer | `drawer.tsx` | Slide-over panel with footer/actions |
| ConfirmDialog | `confirm-dialog.tsx` | Confirmation with destructive-action warnings |
| Tooltip | `tooltip.tsx` | Hover/focus tooltip |
| Toast | `toast.tsx` | Toast store + Toaster; variants success/warning/error/info; stack cap and lifetime |
| Skeleton / TableSkeleton / DetailSkeleton | `skeleton.tsx` | Loading placeholders |
| CopyButton / CopyText | `copy-button.tsx`, `copy-text.tsx` | Clipboard copy with feedback |
| CountUp | `count-up.tsx` | Animated KPI numbers |
| FormErrorSummary | `form-error-summary.tsx` | Form-level error summary with jump links |
| SettingEditor | `setting-editor.tsx` | Typed settings editor |
| StatusLegend | `status-legend.tsx` | Status legend for charts/heatmaps |
| PrintSection | `print-section.tsx` | Printable section wrapper |

Storybook stories exist for: Button, Input, Badge, Foundations (colors, type scale, elevation, radii, icons, controls).

## 2. Layout / shell components (`src/components/layout`)

`sidebar`, `breadcrumbs`, `account-menu`, `profile-dialog`, `session-expiry-dialog`, `notification-inbox`, `command-palette`, `shortcuts-help`, `about-dialog`, `brand` (BrandMark/BrandWordmark), `page` (Page, PageHeader, Section).

## 3. Feedback components (`src/components/feedback`)

`error-boundary`, `error-state`, `inline-error`, `not-found`, `permission-denied`, `empty-state`, `offline-banner`, `page-skeleton`, `retry-status-bar`.

## 4. Duplicated / inconsistent components

- No exact duplicate implementations found; shared behavior is centralized in the primitives above.
- Legacy hand-written input/select wrappers may exist in pages, but pages use the shared primitives.
- `src/api.ts` and `src/api/client.ts` overlap (legacy vs typed client); migration to the typed client is in progress.

## 5. Outdated components

- Storybook files (`*.stories.tsx`) duplicate primitive usage; they are additive, not duplicates.
- `coverage/` output directories are committed and should not be (see `.gitignore`).

## 6. Shared layouts

- Application shell: `src/App.tsx` + `src/pages/Dashboard.tsx` shell (sidebar, top bar, mobile drawer/tabs).
- Page containers: `Page`, `PageHeader`, `Section` in `src/components/layout/page.tsx`.
