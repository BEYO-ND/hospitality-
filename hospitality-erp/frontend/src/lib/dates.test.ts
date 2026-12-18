import { dateRangePreset } from "./dates";

const now = new Date("2026-12-18T10:00:00Z");

test("today is a single day", () => {
  expect(dateRangePreset("today", now)).toEqual({ start: "2026-12-18", end: "2026-12-18" });
});

test("last 7 and 30 days are inclusive windows", () => {
  expect(dateRangePreset("7d", now)).toEqual({ start: "2026-12-12", end: "2026-12-18" });
  expect(dateRangePreset("30d", now)).toEqual({ start: "2026-11-19", end: "2026-12-18" });
});

test("this month starts on the first day", () => {
  expect(dateRangePreset("month", now)).toEqual({ start: "2026-12-01", end: "2026-12-18" });
});
