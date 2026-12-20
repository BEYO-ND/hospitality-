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

## Typography

- **Inter** for the interface: compact, legible at 12-14px in tables.
- **Fraunces** for display moments only: page titles, login headline, modal
  titles. The serif gives the product its hospitality character.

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

Button variants: `default` (green primary), `accent` (orange secondary
emphasis), `danger` (red destructive), `secondary` (neutral white outline),
`ghost` (green text).

Badge variants map to the system: success = light green/deep green,
warning = light orange/deep orange, danger = light red/dark red.

Stat cards (`ui/stat-card.tsx`) are white KPI cards with a green, orange or
red top indicator and icon chip - used on Reports and ready for any dashboard.
