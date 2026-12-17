# Frontend

React + TypeScript + Vite client for the Hospitality Management ERP.

## Status

Phase 1 scaffold: login (email, password, tenant code), bearer session in memory and a dashboard that lists the membership's permission codes. The UI stack from the blueprint (Tailwind, shadcn/ui, TanStack Query, Zustand, React Hook Form, Zod) is added in the UI phase.

## Layout

```
index.html
vite.config.ts        Dev proxy /api -> http://localhost:8000
src/
  main.tsx
  App.tsx             Login/dashboard switch
  api.ts              Typed fetch client for /api/v1
  pages/Login.tsx
  pages/Dashboard.tsx
  styles.css
```

## Run

```bash
cd hospitality-erp/frontend
npm install
npm run dev        # http://localhost:5173, API proxied to :8000
npm run build      # tsc -b && vite build
```

The backend must be running for login to succeed.
