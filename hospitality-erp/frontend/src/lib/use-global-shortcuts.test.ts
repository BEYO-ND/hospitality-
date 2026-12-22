import { runShortcut } from "./use-global-shortcuts";

function press(key: string, target: EventTarget = document.body, options: KeyboardEventInit = {}) {
  const event = new KeyboardEvent("keydown", { key, bubbles: true, cancelable: true, ...options });
  target.dispatchEvent(event);
  return event;
}

afterEach(() => {
  document.body.innerHTML = "";
});

test("slash focuses the first search input", () => {
  const search = document.createElement("input");
  search.setAttribute("aria-label", "Search");
  document.body.appendChild(search);

  expect(runShortcut(press("/"))).toBe(true);
  expect(document.activeElement).toBe(search);
});

test("n jumps to the first create form control", () => {
  const section = document.createElement("div");
  section.id = "new-role";
  const input = document.createElement("input");
  section.appendChild(input);
  document.body.appendChild(section);

  expect(runShortcut(press("n"))).toBe(true);
  expect(document.activeElement).toBe(input);
});

test("ctrl+s submits the form around the focused control", () => {
  const form = document.createElement("form");
  const input = document.createElement("input");
  form.appendChild(input);
  document.body.appendChild(form);
  const submit = vi.fn((event: Event) => event.preventDefault());
  form.addEventListener("submit", submit);

  input.focus();
  expect(runShortcut(press("s", input, { ctrlKey: true }))).toBe(true);
  expect(submit).toHaveBeenCalledTimes(1);
});

test("typing does not trigger the single-key shortcuts", () => {
  const search = document.createElement("input");
  search.setAttribute("aria-label", "Search");
  const typed = document.createElement("input");
  document.body.append(search, typed);
  typed.focus();

  expect(runShortcut(press("n", typed))).toBe(false);
  expect(document.activeElement).toBe(typed);
});

test("escape closes an open details before blurring", () => {
  const details = document.createElement("details");
  details.open = true;
  document.body.appendChild(details);

  expect(runShortcut(press("Escape"))).toBe(true);
  expect(details.open).toBe(false);
});

test("escape blurs the focused control", () => {
  const input = document.createElement("input");
  document.body.appendChild(input);
  input.focus();

  runShortcut(press("Escape", input));
  expect(document.activeElement).not.toBe(input);
});
