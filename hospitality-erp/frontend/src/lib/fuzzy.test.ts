import { fuzzyMatch } from "./fuzzy";

test("matches subsequences and reports indices", () => {
  expect(fuzzyMatch("Finance", "fin")).toEqual({ score: 0, indices: [0, 1, 2] });
  expect(fuzzyMatch("Reservations", "rsv")?.indices).toEqual([0, 2, 5]);
});

test("returns null when the query is not a subsequence", () => {
  expect(fuzzyMatch("Finance", "folio")).toBeNull();
});

test("prefers matches that start earlier and are tighter", () => {
  const early = fuzzyMatch("Folio", "fol");
  const late = fuzzyMatch("Profile old", "fol");
  expect(early && late && early.score < late.score).toBe(true);
});

test("an empty query matches everything equally", () => {
  expect(fuzzyMatch("Anything", "  ")).toEqual({ score: 0, indices: [] });
});
