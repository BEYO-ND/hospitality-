import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

export type Theme = "light" | "dark";

interface ThemeState {
  theme: Theme;
  toggle: () => void;
}

export const useThemeStore = create<ThemeState>()(
  persist(
    (set) => ({
      theme: "light",
      toggle: () => set((state) => ({ theme: state.theme === "light" ? "dark" : "light" })),
    }),
    { name: "hospitality-theme", storage: createJSONStorage(() => localStorage) },
  ),
);

export function applyTheme(theme: Theme): void {
  const apply = () => document.documentElement.classList.toggle("dark", theme === "dark");
  const doc = document as Document & { startViewTransition?: (callback: () => void) => void };
  const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  if (doc.startViewTransition && !reducedMotion) {
    doc.startViewTransition(apply);
  } else {
    apply();
  }
}
