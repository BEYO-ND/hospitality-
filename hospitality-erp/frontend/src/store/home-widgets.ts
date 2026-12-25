import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

export type HomeWidgetId = "glance" | "kpis" | "board" | "charts";

interface HomeWidgetsState {
  visible: Record<HomeWidgetId, boolean>;
  toggle: (id: HomeWidgetId) => void;
}

const DEFAULT_VISIBLE: Record<HomeWidgetId, boolean> = {
  glance: true,
  kpis: true,
  board: true,
  charts: true,
};

export const useHomeWidgets = create<HomeWidgetsState>()(
  persist(
    (set) => ({
      visible: DEFAULT_VISIBLE,
      toggle: (id) =>
        set((state) => ({
          visible: { ...state.visible, [id]: !state.visible[id] },
        })),
    }),
    { name: "hospitality-home-widgets", storage: createJSONStorage(() => localStorage) },
  ),
);
