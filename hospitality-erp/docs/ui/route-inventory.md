# Page and Route Inventory

The application uses a hash router. Routes are `#<id>` plus an optional query string for nested/detail views.

## 1. Route definitions

Route ids are declared in the nav groups and `pageLoaders` map in `src/pages/Dashboard.tsx`.

| Route id | Page component | Nav group | Notes |
| --- | --- | --- | --- |
| `home` | `Home` (`src/pages/Home.tsx`) | Overview | Dashboard landing |
| `frontdesk` | `FrontDesk` | Front office | Reservation/folio access |
| `reservations` | `Reservations` | Front office | `?tab=` for website requests |
| `guests` | `Guests` | Front office | `?guest=<id>` for guest detail |
| `folio` | `FolioDetail` | Front office | `?folio=<id>` for folio detail |
| `housekeeping` | `Housekeeping` | Front office | Housekeeping board |
| `pos` | `Pos` | Sales | Point of sale |
| `restaurant` | `Restaurant` | Sales | Restaurant orders/kitchen |
| `kitchen` | `Kitchen` | Sales | Kitchen tickets |
| `inventory` | `Inventory` | Stock | Stock movements |
| `procurement` | `Procurement` | Stock | Purchase requests/orders |
| `laundry` | `Laundry` | Stock | Laundry jobs |
| `finance` | `Finance` | Finance | Journal/AP |
| `billing` | `Billing` | Finance | Invoices/subscriptions |
| `hr` | `Hr` | People | Payroll/shifts/leave |
| `properties` | `PropertyManagement` | Administration | Property list/setup |
| `access` | `Access` | Administration | Users & roles/memberships |
| `notifications` | `Notifications` | Administration | Notification templates |
| `integrations` | `Integrations` | Administration | Website connections |
| `platform` | `PlatformAdmin` | Administration | Platform admin (admin only) |
| `reports` | `Reports` | Administration | Reports |
| `permissions` | `Permissions` (admin only) | Administration | Permission catalog |

Additional routes:

- Login view: public, rendered by `src/App.tsx` when no session exists (`#/login` is not used; the shell swaps to the login screen).
- Unknown hash: renders the `NotFound` route state.
- Route params via query string: `?tab=`, `?guest=`, `?folio=` (see `useHashParam`).

## 2. Public / private

- **Public**: login screen (no session).
- **Private**: every route above; access requires a session and is additionally filtered by granted permissions.

## 3. Nested routes / view switching

- Tab switching inside a module (`?tab=`).
- Record detail as a sub-view of a list (`?guest=`, `?folio=`), not a separate route.
- Mobile bottom tab bar (`home`, `frontdesk`, `reservations`, `restaurant`) mirrors the sidebar for small screens.

## 4. Role-specific pages

- Permission-gated nav groups are filtered by granted permission codes (e.g. `platform.admin`, `identity.role.read`, `hr.payroll.read`).
- Platform Admin and Permissions pages require platform-admin/identity permissions.

## 5. Missing / duplicate routes

- No duplicate route ids found.
- Missing: none blocking; the app intentionally has no create/edit route per record (records open in detail drawers/panels driven by query params).
