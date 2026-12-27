# Visual Interface Audit

Scope: `hospitality-erp/frontend` (React + Tailwind + token CSS variables).

## 1. Alignment and layout

- The shell uses flex layouts with consistent gap/spacing tokens; no raw `px-[...]` spacing values found in components.
- Page content is centered through shared `Page`/`PageHeader` primitives; widths are content-driven (max-width utilities), not fixed pixel widths.
- Tables use CSS grid for skeleton rows; explicit col widths are reserved via `<col>` elements for selection/action columns.
- Inline styles are limited to dynamic values (tab indicator geometry, progress bars, animation delays) and all read theme tokens.

## 2. Colors

- Single identity palette (orange/red/yellow/black/white) is centralized in `src/index.css` as CSS variables (`--color-brand`, `--color-accent`, `--color-danger`, `--color-canvas`, `--color-surface`, `--color-ink`, `--color-muted`, `--color-line`, status and chart tokens).
- Tailwind maps those variables to utility classes in `tailwind.config.js`; no hardcoded hex colors in TS/TSX source.
- Both themes (`:root` and `.dark`) redefine the same token set; components use semantic tokens only.

## 3. Typography

- Font families standardized: `Inter` for UI, `Fraunces` for display; loaded via Fontsource variable packages.
- Type scale exposed as semantic classes/tokens (display/title/heading/body/caption) per the design system notes.
- Line-height, letter-spacing and tabular numerals are defined in `index.css` base layer.

## 4. Spacing

- Spacing is token/utility based (Tailwind scale); no arbitrary numeric spacing values found.
- Border radius standardized: `--radius-control` and `--radius-card`, mapped to Tailwind `rounded-control`/`rounded-card`.
- Elevation uses a small shadow scale (`card`, `lift`, `overlay`, plus decorative `glow`/`gold`).

## 5. Borders and shadows

- Borders use `--color-line`; no border-width arbitrary values found.
- Shadows come from the Tailwind `boxShadow` scale; excessive/legacy ad-hoc shadows were removed.

## 6. Visual clutter / issues observed

- Pull-to-refresh indicator, swipe gestures and tab indicator are the only motion; motion respects reduced-motion tokens where implemented.
- Animated gradient "liquid nav" indicator exists in `index.css`; it is decorative and does not affect content.
- Known follow-ups: none blocking; visual verification is covered by Playwright visual tests at 3 breakpoints (see `npm run test:visual`).

## 7. Conclusion

No blocking visual defects; the design system (tokens, typography, spacing, radii, elevations) is centralized in `src/index.css` + `tailwind.config.js`.
