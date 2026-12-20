import { contrastRatio } from "./contrast";

// Token values mirrored from src/index.css (RGB triplets).
// Identity palette: Green (brand), Orange (accent), Red (danger), White.
const light = {
  surface: [255, 255, 255] as const,
  ink: [38, 53, 45] as const,
  muted: [102, 117, 109] as const,
  brand: [22, 163, 106] as const,
  brandStrong: [8, 116, 67] as const,
  danger: [153, 27, 27] as const,
  success: [8, 116, 67] as const,
  warning: [146, 64, 14] as const,
};

const dark = {
  surface: [18, 29, 23] as const,
  ink: [236, 245, 239] as const,
  muted: [156, 176, 163] as const,
  brand: [61, 220, 151] as const,
  danger: [252, 165, 165] as const,
  success: [110, 231, 183] as const,
  warning: [252, 211, 77] as const,
};

const AA = 4.5;
const AAA = 7;

test("contrast extremes", () => {
  expect(contrastRatio([0, 0, 0], [255, 255, 255])).toBeCloseTo(21, 1);
  expect(contrastRatio([255, 255, 255], [255, 255, 255])).toBe(1);
});

test("light theme text pairs meet WCAG AA", () => {
  expect(contrastRatio(light.ink, light.surface)).toBeGreaterThanOrEqual(AAA);
  expect(contrastRatio(light.muted, light.surface)).toBeGreaterThanOrEqual(AA);
  // Brand green is fill-only in light mode: it clears the 3:1 non-text UI threshold.
  expect(contrastRatio(light.brand, light.surface)).toBeGreaterThanOrEqual(3);
  expect(contrastRatio(light.brandStrong, light.surface)).toBeGreaterThanOrEqual(AA);
  expect(contrastRatio(light.danger, light.surface)).toBeGreaterThanOrEqual(AA);
  expect(contrastRatio(light.success, light.surface)).toBeGreaterThanOrEqual(AA);
  expect(contrastRatio(light.warning, light.surface)).toBeGreaterThanOrEqual(AA);
});

test("dark theme text pairs meet WCAG AA", () => {
  expect(contrastRatio(dark.ink, dark.surface)).toBeGreaterThanOrEqual(AAA);
  expect(contrastRatio(dark.muted, dark.surface)).toBeGreaterThanOrEqual(AA);
  expect(contrastRatio(dark.brand, dark.surface)).toBeGreaterThanOrEqual(AA);
  expect(contrastRatio(dark.danger, dark.surface)).toBeGreaterThanOrEqual(AA);
  expect(contrastRatio(dark.success, dark.surface)).toBeGreaterThanOrEqual(AA);
  expect(contrastRatio(dark.warning, dark.surface)).toBeGreaterThanOrEqual(AA);
});
