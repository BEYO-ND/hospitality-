import { contrastRatio } from "./contrast";

// Token values mirrored from src/index.css (RGB triplets).
// Identity palette: Ink, Ivory, Emerald (brand), Gold (accent).
const light = {
  surface: [255, 253, 248] as const,
  ink: [24, 37, 33] as const,
  muted: [100, 111, 106] as const,
  brand: [11, 107, 77] as const,
  brandStrong: [7, 84, 60] as const,
  danger: [166, 58, 43] as const,
  success: [22, 101, 52] as const,
  warning: [122, 83, 0] as const,
};

const dark = {
  surface: [22, 34, 30] as const,
  ink: [242, 238, 228] as const,
  muted: [163, 174, 168] as const,
  brand: [79, 199, 155] as const,
  danger: [240, 145, 127] as const,
  success: [111, 221, 179] as const,
  warning: [232, 196, 104] as const,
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
  expect(contrastRatio(light.brand, light.surface)).toBeGreaterThanOrEqual(AA);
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
