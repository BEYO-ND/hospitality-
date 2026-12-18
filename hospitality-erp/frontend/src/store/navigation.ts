import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

interface NavigationState {
  recent: string[];
  pinned: string[];
  visit: (id: string) => void;
  togglePin: (id: string) => void;
}

const MAX_RECENT = 5;

export const useNavigationStore = create<NavigationState>()(
  persist(
    (set) => ({
      recent: [],
      pinned: [],
      visit: (id) =>
        set((state) => ({
          recent: [id, ...state.recent.filter((item) => item !== id)].slice(0, MAX_RECENT),
        })),
      togglePin: (id) =>
        set((state) => ({
          pinned: state.pinned.includes(id)
            ? state.pinned.filter((item) => item !== id)
            : [...state.pinned, id],
        })),
    }),
    { name: "hospitality-navigation", storage: createJSONStorage(() => localStorage) },
  ),
);
