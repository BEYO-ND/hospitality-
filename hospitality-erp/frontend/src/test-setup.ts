import "@testing-library/jest-dom/vitest";
import { configure } from "@testing-library/dom";
import { afterEach } from "vitest";

// Page tests are slow when the whole suite runs in parallel.
configure({ asyncUtilTimeout: 5000 });

// Table state lives in the hash: never leak it from one test to the next.
afterEach(() => {
  window.history.replaceState(null, "", window.location.pathname);
});
