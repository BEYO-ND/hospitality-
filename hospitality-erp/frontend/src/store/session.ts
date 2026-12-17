import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import type { LoginResponse } from "../api";

interface SessionState {
  session: LoginResponse | null;
  setSession: (session: LoginResponse) => void;
  clear: () => void;
}

export const useSessionStore = create<SessionState>()(
  persist(
    (set) => ({
      session: null,
      setSession: (session) => set({ session }),
      clear: () => set({ session: null }),
    }),
    {
      name: "hospitality-session",
      storage: createJSONStorage(() => sessionStorage),
    },
  ),
);
