import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";
import { create } from "zustand";
import { cn } from "../../lib/utils";

export type ToastVariant = "success" | "error" | "info";

export interface ToastItem {
  id: number;
  message: string;
  variant: ToastVariant;
}

interface ToastState {
  toasts: ToastItem[];
  push: (message: string, variant?: ToastVariant) => void;
  dismiss: (id: number) => void;
}

let nextId = 1;
const TOAST_MS = 5000;

export const useToastStore = create<ToastState>((set) => ({
  toasts: [],
  push: (message, variant = "info") => {
    const id = nextId++;
    set((state) => ({ toasts: [...state.toasts, { id, message, variant }] }));
    setTimeout(() => {
      set((state) => ({ toasts: state.toasts.filter((item) => item.id !== id) }));
    }, TOAST_MS);
  },
  dismiss: (id) => set((state) => ({ toasts: state.toasts.filter((item) => item.id !== id) })),
}));

export function toast(message: string, variant: ToastVariant = "info") {
  useToastStore.getState().push(message, variant);
}

const variantMeta: Record<ToastVariant, { icon: typeof Info; chip: string; accent: string }> = {
  success: { icon: CheckCircle2, chip: "bg-brand-soft text-brand-strong", accent: "border-l-brand" },
  error: { icon: AlertCircle, chip: "bg-danger/10 text-danger", accent: "border-l-danger" },
  info: { icon: Info, chip: "bg-brand-soft text-brand-strong", accent: "border-l-brand" },
};

export function Toaster() {
  const toasts = useToastStore((state) => state.toasts);
  const dismiss = useToastStore((state) => state.dismiss);
  return (
    <div aria-live="polite" className="fixed bottom-4 right-4 z-50 grid w-full max-w-sm gap-2">
      {toasts.map((item) => {
        const meta = variantMeta[item.variant];
        const Icon = meta.icon;
        return (
          <div
            key={item.id}
            role="status"
            className={cn(
              "flex animate-fade-up items-start gap-3 rounded-card border border-line border-l-2 bg-surface px-3.5 py-3 text-sm shadow-lift motion-reduce:animate-none",
              meta.accent,
            )}
          >
            <span className={cn("mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full", meta.chip)}>
              <Icon size={13} aria-hidden="true" />
            </span>
            <span className="min-w-0 flex-1 break-words pt-0.5 text-ink">{item.message}</span>
            <button
              aria-label="Dismiss"
              className="rounded p-1 text-muted transition-colors hover:bg-canvas hover:text-ink"
              onClick={() => dismiss(item.id)}
            >
              <X size={13} aria-hidden="true" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
