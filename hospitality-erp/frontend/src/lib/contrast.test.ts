import { contrastRatio } from "./contrast";

// Token values mirrored from src/index.css (RGB triplets).
const light = {
  surface: [255, 255, 255] as const,
  ink: [31, 41, 55] as const,
  muted: [107, 114, 128] as const,
  brandStrong: [30, 64, 175] as const,
  danger: [185, 28, 28] as const,
  success: [22, 101, 52] as const,
  warning: [146, 64, 14] as const,
};

const dark = {
  surface: [31, 41, 55] as const,
  ink: [243, 244, 246] as const,
  muted: [156, 163, 175] as const,
  brand: [96, 165, 250] as const,
  danger: [248, 113, 113] as const,
  success: [74, 222, 128] as const,
  warning: [251, 191, 36] as const,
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
