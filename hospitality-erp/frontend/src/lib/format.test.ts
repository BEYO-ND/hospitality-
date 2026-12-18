import { formatDate, formatDateTime, formatMoney } from "./format";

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
