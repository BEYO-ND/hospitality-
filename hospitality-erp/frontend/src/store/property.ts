import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";

interface PropertyState {
  propertyId: string | null;
  setPropertyId: (id: string | null) => void;
}

export const usePropertyStore = create<PropertyState>()(
  persist(
    (set) => ({
      propertyId: null,
      setPropertyId: (propertyId) => set({ propertyId }),
    }),
    { name: "hospitality-property", storage: createJSONStorage(() => localStorage) },
  ),
);
