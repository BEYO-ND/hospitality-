import { errorHint } from "./error-copy";

test("maps API status prefixes to actionable hints", () => {
  expect(errorHint("409: Unit is blocked")).toMatch(/refresh/i);
  expect(errorHint("403: forbidden")).toMatch(/administrator/i);
  expect(errorHint("500: boom")).toMatch(/try again/i);
  expect(errorHint("422: invalid")).toMatch(/fields/i);
});

test("returns null for messages without a status", () => {
  expect(errorHint("Network request failed")).toBeNull();
  expect(errorHint("")).toBeNull();
});
