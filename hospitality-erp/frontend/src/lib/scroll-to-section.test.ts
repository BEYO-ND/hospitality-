import { scrollToSection } from "./scroll-to-section";

test("scrolls to the section and focuses its first control", () => {
  const section = document.createElement("div");
  section.id = "create-thing";
  const input = document.createElement("input");
  section.appendChild(input);
  document.body.appendChild(section);
  const scroll = vi.fn();
  section.scrollIntoView = scroll;

  scrollToSection("create-thing");

  expect(scroll).toHaveBeenCalledWith({ behavior: "smooth", block: "start" });
  expect(document.activeElement).toBe(input);
  section.remove();
});

test("does nothing when the section is missing", () => {
  expect(() => scrollToSection("not-there")).not.toThrow();
});
