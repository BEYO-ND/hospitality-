import "@testing-library/jest-dom/vitest";
import { configure } from "@testing-library/dom";

// Page tests are slow when the whole suite runs in parallel.
configure({ asyncUtilTimeout: 5000 });
