import { errorHint } from "./error-copy";

test("maps API status prefixes to actionable hints", () => {
  expect(errorHint("409: Unit is blocked")).toMatch(/refresh/i);
  expect(errorHint("403: forbidden")).toMatch(/administrator/i);
  expect(errorHint("500: boom")).toMatch(/try again/i);
  expect(errorHint("422: invalid")).toMatch(/fields/i);
  expect(errorHint("401: nope")).toMatch(/sign in/i);
  expect(errorHint("404: gone")).toMatch(/refresh/i);
  expect(errorHint("413: big")).toMatch(/too large/i);
  expect(errorHint("429: slow down")).toMatch(/wait/i);
  expect(errorHint("503: down")).toMatch(/try again/i);
  expect(errorHint("418: teapot")).toMatch(/rejected/i);
});

test("gives connection advice for network failures", () => {
  expect(errorHint("Network request failed")).toMatch(/connection/i);
  expect(errorHint("Failed to fetch")).toMatch(/connection/i);
});

test("returns null when there is nothing to say", () => {
  expect(errorHint("")).toBeNull();
  expect(errorHint("something odd")).toBeNull();
});
