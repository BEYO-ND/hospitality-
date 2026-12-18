import { applyTheme, useThemeStore } from "./theme";

afterEach(() => {
  useThemeStore.setState({ theme: "light" });
  applyTheme("light");
});

test("toggles and applies the theme", () => {
  expect(useThemeStore.getState().theme).toBe("light");
  useThemeStore.getState().toggle();
  expect(useThemeStore.getState().theme).toBe("dark");
  applyTheme("dark");
  expect(document.documentElement.classList.contains("dark")).toBe(true);
  applyTheme("light");
  expect(document.documentElement.classList.contains("dark")).toBe(false);
});
