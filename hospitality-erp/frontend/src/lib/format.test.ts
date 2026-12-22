import {
  currencySymbol,
  formatAmount,
  formatDate,
  formatDateTime,
  formatMoney,
  formatNumber,
  formatPercent,
  normalizeAmount,
} from "./format";

test("formats money with a currency and handles empty values", () => {
  expect(formatMoney("18.7000")).toContain("18.70");
  expect(formatMoney(100)).toContain("100.00");
  expect(formatMoney("abc")).toBe("abc");
  expect(formatMoney(null)).toBe("—");
  expect(formatMoney(undefined)).toBe("—");
});

test("formats dates and date-times", () => {
  expect(formatDate("2026-12-18")).toContain("2026");
  expect(formatDate(null)).toBe("—");
  expect(formatDateTime("2026-12-18T10:30:00Z")).toContain("2026");
  expect(formatDateTime(null)).toBe("—");
});

test("normalizes entered amounts", () => {
  expect(normalizeAmount("1,200.5")).toBe("1200.50");
  expect(normalizeAmount(" 42 ")).toBe("42.00");
  expect(normalizeAmount("abc")).toBe("abc");
});

test("formats numbers, amounts and percentages through one layer", () => {
  expect(formatNumber(1234.5, { maximumFractionDigits: 1 })).toContain("1,234.5");
  expect(formatAmount("1200.5")).toContain("1,200.50");
  expect(formatAmount("")).toBe("");
  expect(formatAmount("abc")).toBe("abc");
  expect(formatPercent(12.5)).toMatch(/12\.5\s?%/);
  expect(formatPercent(-3)).toMatch(/-3\.0\s?%/);
  expect(currencySymbol("EUR").length).toBeGreaterThan(0);
});
