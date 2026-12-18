import { cn } from "./utils";

test("keeps only the last conflicting utility", () => {
  expect(cn("px-2", "px-4")).toBe("px-4");
});

test("drops falsy values", () => {
  const hidden = false;
  expect(cn("text-sm", hidden && "hidden", undefined, "font-bold")).toBe("text-sm font-bold");
});
