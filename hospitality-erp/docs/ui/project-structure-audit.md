# Project Structure Audit

Frontend of the Hospitality Plus ERP (repository root: `hospitality-erp`).

## 1. Frontend framework

- **React 18.3** (function components + hooks, `StrictMode` in `src/main.tsx`).
- **Vite 5** for dev server and production builds.
- **TypeScript** (`tsc -b && vite build` for `npm run build`).
- **Tailwind CSS 3.4** with a custom config (`tailwind.config.js`).

## 2. Routing architecture

- Custom **hash-based router** (`src/lib/use-hash-route.ts`, `use-hash-route.ts` exposes `useHashRoute`, `useHashParam`).
- No react-router / TanStack Router.
- Views are selected from the current hash (`#home`, `#reservations?tab=...`) and resolved in `src/pages/Dashboard.tsx` through the `pageLoaders` map plus query-string params for nested/detail views (`?guest=`, `?folio=`, `?tab=`).
- All page components are lazy-loaded (`React.lazy` + `Suspense`).

## 3. Styling technologies

- **Tailwind utility classes** for layout, spacing and state styling.
- **Design tokens**: CSS variables in `src/index.css` (`--color-brand`, `--color-canvas`, `--color-surface`, `--color-ink`, `--color-muted`, `--color-line`, status tokens, chart tokens), exposed to Tailwind via `tailwind.config.js` `theme.extend.colors`.
- Theme switching via a `dark` class on `<html>` (Tailwind `darkMode: "class"`); theme preference persisted in `src/store/theme.ts`.
- Font families: `Inter` (UI) and `Fraunces` (display) via `@fontsource-variable/*` imports in `src/main.tsx`.

## 4. Component libraries

- No third-party UI component library. The app ships its own primitives in `src/components/ui`:
  `button`, `input`, `textarea`, `select`, `checkbox`, `combobox`, `entity-select`, `date-range-field`, `money-input`, `field`, `badge`, `stat-card`, `data-table`, `modal`, `drawer`, `confirm-dialog`, `tooltip`, `toast`, `skeleton`, `copy-button`, `count-up`, `form-error-summary`, `submit-button`, `setting-editor`, `status-legend`, `print-section`, `uuid-input`.
- Layout and shell components in `src/components/layout`: `sidebar`, `breadcrumbs`, `account-menu`, `profile-dialog`, `session-expiry-dialog`, `notification-inbox`, `command-palette`, `shortcuts-help`, `about-dialog`, `brand`, `page`.
- Feedback components in `src/components/feedback`: `error-boundary`, `error-state`, `inline-error`, `not-found`, `permission-denied`, `empty-state`, `offline-banner`, `page-skeleton`, `retry-status-bar`.
- Icons: `lucide-react` (single icon set, see `src/lib/icons.ts`).

## 5. State management

- **Zustand** stores: `session` (auth), `theme`, `navigation` (recent/pinned), `property` (selected property), `home-widgets`.
- **TanStack Query** for server data (`@tanstack/react-query`), with a shared query client (`src/lib/query-client.ts`) and retry/backoff helpers.
- Forms: **react-hook-form** + **zod** resolvers.

## 6. API integration patterns

- Typed OpenAPI client via `openapi-fetch`: `src/api/client.ts` + generated schema `src/api/schema.d.ts` (regenerated with `npm run generate:api`).
- Legacy typed helpers in `src/api.ts`/`src/api/client.ts` are progressively being replaced.
- MSW handlers in `src/test/msw/handlers.ts` for tests.

## 7. Existing build and test commands

From `hospitality-erp/frontend/package.json`:

| Command | Purpose |
| --- | --- |
| `npm run dev` | Vite dev server |
| `npm run build` | `tsc -b && vite build` |
| `npm test` | Vitest unit tests |
| `npm run lint` | ESLint |
| `npm run format` / `npm run format:check` | Prettier |
| `npm run storybook` / `npm run build-storybook` | Storybook |
| `npm run test:e2e` | Playwright e2e |
| `npm run test:visual` | Playwright visual tests |
| `npm run check:bundle` / `npm run check:icons` / `npm run audit` | Bundle, icon, dependency checks |

## 8. Directory layout

```
hospitality-erp/frontend
  index.html, vite.config.ts, tailwind.config.js
  src/
    api/            API client, schema, tests
    components/{ui,layout,feedback}
    lib/            utilities, hooks, formatters, tests
    store/          Zustand stores
    i18n/           message dictionary
    pages/          route views (mostly lazy)
    test/           MSW server, setup
```

## 9. Observations

- Routing is permission-aware: navigation items declare required permission codes, and the sidebar filters groups by granted permissions.
- Route changes are announced (live region) and page titles are synchronized.
- Chunk-load error recovery is handled in `src/main.tsx` (reload once on chunk load failure).
