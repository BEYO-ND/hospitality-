# Hospitality Plus Design System

The frontend is built on a four-color identity palette, warm editorial
typography, and a motion layer that stays out of the way of work.

## Research notes

What guided the direction:

- **Hospitality color language.** Boutique and luxury hotel identities
  consistently pair a deep green or navy with warm ivory and a metallic gold
  accent. The palette below follows that convention while staying usable for a
  data-dense ERP.
- **60-30-10 balance.** Large surfaces (canvas, panels) carry 60% of the color
  weight, structure (text, borders, dark panels) about 30%, and the saturated
  brand colors no more than 10%. This keeps occupancy tables calmer than a
  marketing page.
- **PMS usability research.** Hotel software lives or dies on speed of
  recognition: status must be readable by icon, color and text; layouts must
  breathe; navigation must never shift between screens.
- **Accessibility first.** Every text pair was measured against WCAG 2.x
  (AA = 4.5:1, AAA = 7:1) and the ratios are asserted in
  `src/lib/contrast.test.ts`.

## The four colors

| # | Name | Light | Dark | Role |
|---|------|-------|------|------|
| 1 | Ink | `#182521` | `#F2EEE4` | Text, structure, dark panels |
| 2 | Ivory | `#F5F1E8` | `#0E1714` | Canvas, large surfaces |
| 3 | Emerald | `#0B6B4D` | `#4FC79B` | Brand, primary actions, active states |
| 4 | Gold | `#C9932B` | `#E0B45C` | Accent, emphasis, pinned items |

Everything else is derived from those four by opacity or mixing: surfaces,
borders, muted text, hover tints. `deep` and `paper` are stable tints of Ink and
Ivory used for brand panels that must not flip between themes.

### Rules of use

- **Gold is never text at small sizes** on light surfaces (2.7:1). It is used
  for fills, dots, rings, decorative rules and on dark panels, always with Ink
  or Ivory on top when it carries a label.
- **Emerald carries actions.** Only one filled emerald button per view is the
  primary action; everything else is secondary or ghost.
- **Status hues are functional.** Success, warning, danger and info exist to
  carry meaning (a no-show must not look like a confirmation). They are tuned
  to harmonize with the identity palette but are not part of it.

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
| Aurora drift | Login and shell backdrop | Living brand field, very low contrast |
| Button light sweep | Filled buttons on hover | Affordance on primary actions |
| Press scale | All buttons | Tactile confirmation |
| Active nav indicator | Sidebar | Position without a second color |
| Skeleton shimmer | Loading rows | Perceived speed |
| Live status dot | Checked-in / open badges | "Happening now" |
| Theme cross-fade | Theme toggle | Uses the View Transitions API where available, falls back to an instant switch |

## Components

Primitives live in `src/components/ui`, shell pieces in
`src/components/layout`, and state components in `src/components/feedback`.
Tokens are defined once in `src/index.css` and exposed to Tailwind in
`tailwind.config.js`; components never hardcode a color.
