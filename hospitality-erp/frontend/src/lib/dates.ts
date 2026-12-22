export type DateRangePreset = "today" | "7d" | "30d" | "month";

/** Local calendar day as YYYY-MM-DD (never the UTC day, which can differ near midnight). */
export function isoDate(date: Date = new Date()): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export function todayIso(): string {
  return isoDate();
}

/** The local calendar day `days` from now (negative goes back). */
export function addDaysIso(days: number, now: Date = new Date()): string {
  const date = new Date(now);
  date.setDate(date.getDate() + days);
  return isoDate(date);
}

export function dateRangePreset(preset: DateRangePreset, now: Date = new Date()): { start: string; end: string } {
  const end = new Date(now);
  const start = new Date(now);
  if (preset === "7d") {
    start.setDate(end.getDate() - 6);
  } else if (preset === "30d") {
    start.setDate(end.getDate() - 29);
  } else if (preset === "month") {
    start.setDate(1);
  }
  return { start: isoDate(start), end: isoDate(end) };
}
