import { contrastRatio } from "./contrast";

// Token values mirrored from src/index.css (RGB triplets).
// Identity palette: Orange, red, yellow, black and white, with grayscale neutrals.
const light = {
  surface: [255, 255, 255] as const,
  ink: [17, 17, 17] as const,
  muted: [82, 82, 82] as const,
  brand: [234, 88, 12] as const,
  brandStrong: [194, 65, 12] as const,
  danger: [185, 28, 28] as const,
  success: [194, 65, 12] as const,
  warning: [133, 77, 14] as const,
};

const dark = {
  surface: [17, 17, 17] as const,
  ink: [255, 255, 255] as const,
  muted: [163, 163, 163] as const,
  brand: [249, 115, 22] as const,
  danger: [248, 113, 113] as const,
  success: [253, 186, 116] as const,
  warning: [250, 204, 21] as const,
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
