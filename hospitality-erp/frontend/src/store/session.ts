import { create } from "zustand";
import type { LoginResponse } from "../api";

interface SessionState {
  session: LoginResponse | null;
  setSession: (session: LoginResponse) => void;
  clear: () => void;
}

export const useSessionStore = create<SessionState>((set) => ({
  session: null,
  setSession: (session) => set({ session }),
  clear: () => set({ session: null }),
}));
