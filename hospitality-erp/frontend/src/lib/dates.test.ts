import { addDaysIso, dateRangePreset, isoDate, todayIso } from "./dates";

const now = new Date(2026, 11, 18, 10, 0);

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

test("isoDate uses the local calendar day, not the UTC day", () => {
  expect(isoDate(new Date(2026, 0, 2, 23, 30))).toBe("2026-01-02");
  expect(isoDate(new Date(2026, 0, 2, 0, 30))).toBe("2026-01-02");
});

test("addDaysIso shifts by local days", () => {
  expect(addDaysIso(7, now)).toBe("2026-12-25");
  expect(addDaysIso(-30, now)).toBe("2026-11-18");
  expect(addDaysIso(0, now)).toBe("2026-12-18");
});

test("todayIso is the local day of now", () => {
  expect(todayIso()).toBe(isoDate(new Date()));
});
