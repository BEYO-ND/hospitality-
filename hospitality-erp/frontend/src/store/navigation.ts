import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

export interface RecentRecord {
  id: string;
  label: string;
  sublabel?: string;
  type: "reservation" | "guest" | "folio" | string;
  url: string;
}

interface NavigationState {
  recent: string[];
  pinned: string[];
  recentRecords: RecentRecord[];
  visit: (id: string) => void;
  togglePin: (id: string) => void;
  /** Moves a pinned item to just before another pinned item. */
  reorderPinned: (fromId: string, toId: string) => void;
  /** Keyboard alternative: swaps a pinned item with its neighbor. */
  movePinned: (id: string, direction: -1 | 1) => void;
  visitRecord: (record: RecentRecord) => void;
}

const MAX_RECENT = 5;
const MAX_RECENT_RECORDS = 6;

export const useNavigationStore = create<NavigationState>()(
  persist(
    (set) => ({
      recent: [],
      pinned: [],
      recentRecords: [],
      visit: (id) =>
        set((state) => ({
          recent: [id, ...state.recent.filter((item) => item !== id)].slice(0, MAX_RECENT),
        })),
      togglePin: (id) =>
        set((state) => ({
          pinned: state.pinned.includes(id) ? state.pinned.filter((item) => item !== id) : [...state.pinned, id],
        })),
      reorderPinned: (fromId, toId) =>
        set((state) => {
          if (fromId === toId || !state.pinned.includes(fromId) || !state.pinned.includes(toId)) {
            return state;
          }
          const next = state.pinned.filter((item) => item !== fromId);
          next.splice(next.indexOf(toId), 0, fromId);
          return { pinned: next };
        }),
      movePinned: (id, direction) =>
        set((state) => {
          const index = state.pinned.indexOf(id);
          const target = index + direction;
          if (index < 0 || target < 0 || target >= state.pinned.length) {
            return state;
          }
          const next = [...state.pinned];
          [next[index], next[target]] = [next[target], next[index]];
          return { pinned: next };
        }),
      visitRecord: (record) =>
        set((state) => ({
          recentRecords: [record, ...state.recentRecords.filter((item) => !(item.id === record.id && item.type === record.type))].slice(0, MAX_RECENT_RECORDS),
        })),
    }),
    { name: "hospitality-navigation", storage: createJSONStorage(() => localStorage) },
  ),
);
