export type DateRangePreset = "today" | "7d" | "30d" | "month";

function iso(date: Date): string {
  return date.toISOString().slice(0, 10);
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
  return { start: iso(start), end: iso(end) };
}
