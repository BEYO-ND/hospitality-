# Frontend

React + TypeScript + Vite client for the Hospitality Management ERP.

## Status

Phase 1 scaffold plus first module pages: login (email, password, tenant code), bearer session in memory, a dashboard with Reservations (list + create), Folio (load, lines, payments, record payment) and Permissions views. Tailwind CSS and shadcn-style `Button`/`Input` primitives are in place; TanStack Query, Zustand, React Hook Form and Zod are added in the UI phase.

## Layout

```
index.html
vite.config.ts        Dev proxy /api -> http://localhost:8000
src/
  main.tsx
  App.tsx             Login/dashboard switch
  api.ts              Typed fetch client for /api/v1
  pages/Login.tsx
  pages/Dashboard.tsx Tabs for reservations, folio and permissions
  pages/Reservations.tsx
  pages/FolioDetail.tsx
  styles.css
```

## Quality gates

```bash
npm run lint          # eslint (typescript, react-hooks, jsx-a11y)
npm run format:check  # prettier
npm test              # vitest + testing-library
npm run build         # tsc -b && vite build
npm run check:bundle  # bundle-size budget (after build)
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
