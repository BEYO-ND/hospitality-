# Frontend

React + TypeScript + Vite client for the Hospitality Management ERP.

## Status

Full application shell with hash routing, permission-aware navigation, and module pages for the whole product surface: Home dashboard, Reservations, Folio, Housekeeping, Restaurant, Inventory, Procurement, Laundry, Finance, Billing, HR, Platform Admin, Access and Reports. Light and dark themes, a command palette (`Ctrl/Cmd+K`), keyboard shortcuts (`?`), and a mobile layout (bottom tabs, drawer, pull-to-refresh).

The visual language is documented in [`../docs/design-system.md`](../docs/design-system.md): an orange, red, yellow, black and white identity palette, grayscale neutrals, a semantic type scale, three elevations and a shared motion library.

## Layout

```
index.html
vite.config.ts        Dev proxy /api -> http://localhost:8000, vitest config
playwright.config.ts  Visual regression (Storybook stories + app pages at 3 breakpoints)
src/
  main.tsx
  App.tsx             Login/dashboard switch, offline banner, toaster
  api.ts              Typed fetch client for /api/v1 (+ ApiError with request ids)
  api/client.ts       Generated OpenAPI client
  pages/              One file per module page (+ tests)
  components/
    layout/           Sidebar, breadcrumbs, command palette, account menu, page shell
    ui/               Button, inputs, badges, DataTable, modal, drawer, toast, ...
    feedback/         Empty/error states, error boundary, offline banner, skeletons
  store/              Zustand stores (session, theme, property, navigation)
  i18n/               Message dictionary and `t()`
  lib/                Formatting, dates, contrast checks, fuzzy match, hooks
  index.css           Design tokens, motion, base typography
```

## Quality gates

```bash
npm run lint           # eslint (typescript, react-hooks, jsx-a11y, spacing-scale rule)
npm run format:check   # prettier
npm test               # vitest + testing-library (axe checks run in every page test)
npm run test:coverage  # same with v8 coverage thresholds
npm run build          # tsc -b && vite build
npm run check:bundle   # per-route bundle budgets (after build)
npm run check:icons    # lucide tree-shaking audit (after build)
npm run test:visual    # playwright pixel snapshots (after build-storybook)
```

## Run

```bash
cd hospitality-erp/frontend
npm install
npm run dev        # http://localhost:5173, API proxied to :8000
npm run build      # tsc -b && vite build
npm test           # vitest (jsdom)
npm run storybook  # component catalog on :6006
npm run generate:api  # regenerate the typed client from ../docs/openapi.json
```

The backend must be running for login to succeed.
