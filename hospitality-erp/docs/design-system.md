# Hospitality Plus Design System

The frontend is built on a four-color identity palette - green, orange, red
and white - warm neutral surfaces, editorial typography, and a motion layer
that stays out of the way of work.

## Research notes

What guided the direction:

- **Hospitality color language.** Green signals calm, freshness and "all is
  well" for guests and staff; warm orange adds the hospitality glow; deep red
  is reserved for the things that genuinely need attention.
- **60-30-10 balance.** White and the #F7F9F7 canvas carry most of the weight,
  structure (text, borders, the green sidebar) comes second, and saturated
  color is limited to actions, indicators and alerts.
- **PMS usability research.** Hotel software lives or dies on speed of
  recognition: status must be readable by icon, color and text; layouts must
  breathe; navigation must never shift between screens.
- **Accessibility first.** Every text pair was measured against WCAG 2.x
  (AA = 4.5:1, AAA = 7:1) and the ratios are asserted in
  `src/lib/contrast.test.ts`.

## The palette

| Name | Hex | Role |
|------|-----|------|
| Primary Green | `#16A36A` | Brand identity: marks, dots, focus rings, indicators |
| Light Green | `#DDF5E8` | Active pills, success badges, soft fills |
| Deep Green | `#087443` | Sidebar and brand panels, filled primary actions, safe green text |
| Primary Orange | `#F59E0B` | Secondary highlight, accent CTAs, active indicators |
| Light Orange | `#FFF0D1` | Warning badges and warm supporting backgrounds |
| Deep Orange | `#D97706` | Orange hover/active states |
| Primary Red | `#991B1B` | Destructive actions, errors, critical alerts |
| Light Red | `#FEE2E2` | Error backgrounds |
| White | `#FFFFFF` | Cards and content surfaces |
| Canvas | `#F7F9F7` | Application background |
| Ink | `#26352D` | Main text |
| Secondary text | `#718078` | Supporting text (token uses `#66756D`, see below) |

### Rules of use

- **Green is the brand.** Filled primary buttons use Deep Green (#087443) with
  white text so the label keeps AA contrast - #16A36A with white text only
  reaches 3.2:1. #16A36A stays the identity color everywhere text does not sit
  on it (marks, rings, dots, charts, focus).
- **Orange is the highlight, not the default.** Orange buttons carry dark ink
  text (6:1); white on orange fails.
- **Red means trouble.** Only destructive actions, errors and critical alerts.
- **Two values are nudged for AA:** secondary text `#66756D` (from #718078,
  4.15:1 → 4.85:1) and warning text `#92400E` on light orange (#D97706 only
  reaches 2.8:1 there). Both read the same at a glance.
- On the deep green sidebar, only near-white text passes AA - nav items are
  white, eyebrows are white/75, and the active pill inverts to Light Green
  with Deep Green text (5.1:1).

### Semantic aliases

Component code should speak in meaning, not hue:

| Alias | Token | Meaning |
|---|---|---|
| `positive` | `success` (Deep Green) | Saved, confirmed, in good standing |
| `attention` | `warning` (deep orange on light orange) | Needs a human decision |
| `critical` | `danger` (Dark Red) | Failure, destructive action, alert |

### Elevation

Exactly three elevations exist; everything else is emphasis.

| Token | Use |
|---|---|
| `shadow-card` | Resting surfaces: panels, tables, KPI cards |
| `shadow-lift` | Hover state of interactive cards |
| `shadow-overlay` | Things above the page: modals, drawers, toasts, menus |

`shadow-glow` and `shadow-gold` are brand emphasis on primary actions, not
elevation.

### Chart palette

Charts use `chart.1` … `chart.5` in this fixed order so the same series always
reads the same color: green (`#16A36A`), orange (`#F59E0B`), deep green
(`#087443`), red (`#991B1B`), neutral (`#718078`). Dark mode swaps to the
lighter variants. Never introduce a series color outside this set.

### Icons

`src/lib/icons.ts` exports `ICON` (`xs` 12, `sm` 14, `md` 16, `lg` 18, `xl`
24). Use it instead of ad-hoc size props.

### Focus rings

The default ring is brand green. On deep-green panels add the `on-deep` class
to the container so the ring switches to paper white - a green ring on green
is invisible. Ring contrast is verified against every surface it can land on.

## Content & copy

- **Casing convention:** headings are sentence case ("New reservation");
  module names keep their capitalized form ("Reservations", "Platform Admin").
- **Status values are data, not copy:** badges show the API enum
  ("checked in"), never a paraphrased label.
- **Empty states lead with a verb:** "Create the first reservation...",
  "Adjust your filters, or add the first record."
- **Confirmations name the object:** "Cancel order ORD-1042?", and
  destructive confirms use the red button.
- **API errors get an actionable hint** derived from the status code
  (`src/lib/error-copy.ts`), next to the raw detail and request id.
- **i18n:** the shell and the auth flow are fully migrated to
  `src/i18n/messages.ts`; dates and money always go through `Intl`
  (`src/lib/format.ts`). Page-level strings are the remaining migration
  surface - new strings should be added to the dictionary, not inline.

## Typography

- **Inter** for the interface: compact, legible at 12-14px in tables.
- **Fraunces** for display moments only: page titles, login headline, modal
  titles. The serif gives the product its hospitality character.

Components use the semantic type scale from `index.css` instead of composing
raw font classes:

| Class | Use |
|---|---|
| `type-display` | Hero and login headline (fluid `clamp()`, tight tracking) |
| `type-title` | Page and dialog-level titles |
| `type-heading` | Section and card headings |
| `type-body` | Default body copy |
| `type-caption` | Metadata, eyebrows, micro-labels |

Color is always applied separately (`text-ink`, `text-muted`,
`text-white` on brand panels) so the scale works on every surface.

## Motion ("dynamic UI")

All motion respects `prefers-reduced-motion` (shipped globally in
`index.css`).

| Pattern | Where | Purpose |
|---|---|---|
| Route progress sweep | Top of shell, on navigation | Feedback that a lazy page is loading |
| Page fade-up | Content pane, keyed by route | Continuity between pages |
| Aurora drift | Login backdrop | Living brand field, very low contrast |
| Button light sweep | Filled buttons on hover | Affordance on primary actions |
| Press scale | All buttons | Tactile confirmation |
| Active nav indicator | Sidebar | Position without a second color |
| Skeleton shimmer | Loading rows | Perceived speed |
| Live status dot | Checked-in / open badges | "Happening now" |
| Theme cross-fade | Theme toggle | View Transitions API where available |

## Components

Primitives live in `src/components/ui`, shell pieces in
`src/components/layout`, and state components in `src/components/feedback`.
Tokens are defined once in `src/index.css` and exposed to Tailwind in
`tailwind.config.js`; components never hardcode a color.

## Responsive & mobile

- Below `lg`, the sidebar becomes a drawer (button, edge-swipe to open,
  swipe-left to close) and a bottom tab bar covers the four most-used modules:
  Home, Bookings, Rooms, Dining.
- Tables become cards below `md` (`DataTable` switches automatically).
- Pull-to-refresh at the top of the page invalidates the active queries.
- Toasts and sticky form action bars are offset above the tab bar, and the
  tab bar respects `env(safe-area-inset-bottom)`.

Button variants: `default` (green primary), `accent` (orange secondary
emphasis), `danger` (red destructive), `secondary` (neutral white outline),
`ghost` (green text).

Badge variants map to the system: success = light green/deep green,
warning = light orange/deep orange, danger = light red/dark red.

Stat cards (`ui/stat-card.tsx`) are white KPI cards with a green, orange or
red top indicator and icon chip - used on Reports and ready for any dashboard.
