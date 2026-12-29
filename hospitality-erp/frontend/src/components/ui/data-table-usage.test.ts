/**
 * Every data table in the app must go through the shared DataTable component,
 * so sorting/filtering/pagination/export/mobile behavior stays consistent.
 * Raw <table> markup is only allowed for non-tabular layouts.
 */
const sources = import.meta.glob("/src/**/*.tsx", {
  eager: true,
  query: "?raw",
  import: "default",
}) as Record<string, string>;

const ALLOWED_RAW_TABLES = new Set([
  "/src/components/ui/data-table.tsx", // the shared implementation itself
  "/src/pages/Home.tsx", // calendar grid and its screen-reader summary
  "/src/pages/Reservations.tsx", // print/detail key-value layout (not tabular data)
  "/src/pages/Pos.tsx", // receipt/print key-value layout (not tabular data)
  "/src/pages/Laundry.tsx", // compact pending added-lines list (not a full data table)
  "/src/pages/Calendar.tsx", // calendar grid (weekday headers + day cells)
]);

test("pages render tables through the shared DataTable", () => {
  const offenders = Object.entries(sources)
    .filter(([path, source]) => source.includes("<table") && !ALLOWED_RAW_TABLES.has(path))
    .map(([path]) => path);
  expect(offenders).toEqual([]);
});
