# Hospitality Plus Design System

The frontend uses an orange, red, yellow, black and white identity palette.
Neutral grays are reserved for readable supporting text, borders and subtle
surface separation. The interface pairs this palette with editorial
typography and motion that stays out of the way of work.

## Research notes

What guided the direction:

- **Warm brand identity.** Orange carries the brand and primary actions,
  yellow highlights supporting actions, and red marks errors or destructive
  actions.
- **60-30-10 balance.** White and near-white surfaces carry most of the
  weight, black text and neutral gray structure come second, and saturated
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
| Orange | `#EA580C` | Primary brand, interactive actions, focus rings |
| Deep orange | `#C2410C` | High-contrast orange text and primary actions |
| Soft orange | `#FFEDD5` | Active pills, success badges and soft fills |
| Yellow | `#FACC15` | Secondary highlights, accent actions and charts |
| Deep yellow | `#A16207` | High-contrast yellow status text |
| Red | `#B91C1C` | Errors, destructive actions and critical alerts |
| Soft red | `#FEE2E2` | Error backgrounds |
| Black | `#111111` | Main text, sidebar and dark brand panels |
| White | `#FFFFFF` | Cards and content surfaces |
| Neutral gray | `#525252` / `#E5E5E5` | Supporting text and subtle borders |
| Canvas | `#FAFAFA` | Application background |

### Rules of use

- **Orange is the brand.** Bright orange is used for marks, indicators and
  non-text accents. Deep orange is used for text and filled actions on white
  so labels meet WCAG AA.
- **Yellow is a supporting accent.** Yellow actions use black text; yellow is
  never used for small text on white.
- **Red means trouble.** Reserve it for errors, destructive actions and
  critical alerts.
- **Use grayscale neutrals for hierarchy.** Black is primary text, `#525252`
  is supporting text, and light gray separates surfaces without introducing
  another hue.
- On black brand panels, use white text. Yellow and orange provide accents;
  never place low-contrast white text over bright orange or yellow.

### Semantic aliases

Component code should speak in meaning, not hue:

| Alias | Token | Meaning |
|---|---|---|
| `positive` | `success` (Deep orange) | Saved, confirmed, in good standing |
| `attention` | `warning` (deep yellow on soft yellow) | Needs a human decision |
| `critical` | `danger` (Red) | Failure, destructive action, alert |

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
reads the same color: orange (`#F97316`), deep yellow (`#CA8A04`), red
(`#B91C1C`), black (`#111111`), and deep orange (`#C2410C`). Dark mode swaps
black for white and uses lighter shades where needed. Never introduce a series
color outside this set.

### Icons

`src/lib/icons.ts` exports `ICON` (`xs` 12, `sm` 14, `md` 16, `lg` 18, `xl`
24). Use it instead of ad-hoc size props.

### Focus rings

The default ring is brand orange. On black brand panels add the `on-deep`
class to the container so the ring switches to paper white. Ring contrast is
verified against every surface it can land on.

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
  Home, Bookings, Rooms, Dining. The compact mobile header keeps property
  selection and quick-create actions available without horizontal scrolling.
- The login page keeps its branded hero on small screens above a focused,
  touch-friendly form.
- Tables become cards below `md` (`DataTable` switches automatically).
- Pull-to-refresh at the top of the page invalidates the active queries.
- Toasts and sticky form action bars are offset above the tab bar, and the
  tab bar respects `env(safe-area-inset-bottom)`.

Button variants: `default` (deep orange primary), `accent` (yellow secondary
emphasis), `danger` (red destructive), `secondary` (neutral white outline),
`ghost` (deep orange text).

Badge variants map to the system: success = light orange/deep orange,
warning = light yellow/deep yellow, danger = light red/dark red.

Stat cards (`ui/stat-card.tsx`) are white KPI cards with an orange, yellow or
red top indicator and icon chip - used on Reports and ready for any dashboard.
