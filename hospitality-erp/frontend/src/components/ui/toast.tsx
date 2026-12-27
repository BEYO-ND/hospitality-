import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { create } from "zustand";
import { cn } from "../../lib/utils";
import { t } from "../../i18n/messages";

export type ToastVariant = "success" | "error" | "info";

export interface ToastAction {
  label: string;
  onClick: () => void;
}

export interface ToastItem {
  id: number;
  message: string;
  variant: ToastVariant;
  action?: ToastAction;
}

interface ToastState {
  toasts: ToastItem[];
  push: (message: string, variant?: ToastVariant, action?: ToastAction) => void;
  dismiss: (id: number) => void;
}

let nextId = 1;
const TOAST_MS = 5000;
const MAX_VISIBLE = 3;

export const useToastStore = create<ToastState>((set) => ({
  toasts: [],
  push: (message, variant = "info", action) => {
    const id = nextId++;
    set((state) => ({ toasts: [...state.toasts, { id, message, variant, action }] }));
    setTimeout(() => {
      set((state) => ({ toasts: state.toasts.filter((item) => item.id !== id) }));
    }, TOAST_MS);
  },
  dismiss: (id) => set((state) => ({ toasts: state.toasts.filter((item) => item.id !== id) })),
}));

export function toast(message: string, variant: ToastVariant = "info", action?: ToastAction) {
  useToastStore.getState().push(message, variant, action);
}

const variantMeta: Record<ToastVariant, { icon: typeof Info; chip: string; accent: string; bar: string }> = {
  success: { icon: CheckCircle2, chip: "bg-brand-soft text-brand-strong", accent: "border-l-brand", bar: "bg-brand" },
  error: { icon: AlertCircle, chip: "bg-danger/10 text-danger", accent: "border-l-danger", bar: "bg-danger" },
  info: { icon: Info, chip: "bg-brand-soft text-brand-strong", accent: "border-l-brand", bar: "bg-brand" },
};

export function Toaster() {
  const toasts = useToastStore((state) => state.toasts);
  const dismiss = useToastStore((state) => state.dismiss);
  const [expanded, setExpanded] = useState(false);
  // Keep removed toasts mounted briefly so they can animate out.
  const [leaving, setLeaving] = useState<ToastItem[]>([]);
  const previous = useRef<ToastItem[]>(toasts);

  useEffect(() => {
    const current = new Set(toasts.map((item) => item.id));
    const removed = previous.current.filter((item) => !current.has(item.id));
    previous.current = toasts;
    if (removed.length === 0) {
      return;
    }
    setLeaving((items) => [...items, ...removed]);
    const timeout = setTimeout(() => {
      setLeaving((items) => items.filter((item) => !removed.some((gone) => gone.id === item.id)));
    }, 220);
    return () => clearTimeout(timeout);
  }, [toasts]);

  const visible = expanded ? toasts : toasts.slice(0, MAX_VISIBLE);
  const hiddenCount = toasts.length - visible.length;
  const rendered = [
    ...visible.map((item) => ({ item, leaving: false })),
    ...leaving.map((item) => ({ item, leaving: true })),
  ];

  return (
    <div
      aria-live="polite"
      className="fixed inset-x-4 bottom-20 z-50 grid gap-2 sm:inset-x-auto sm:right-4 sm:w-full sm:max-w-sm lg:bottom-4"
    >
      {rendered.map(({ item, leaving: isLeaving }) => {
        const meta = variantMeta[item.variant];
        const Icon = meta.icon;
        return (
          <div
            key={item.id}
            role={item.variant === "error" ? "alert" : "status"}
            className={cn(
              "relative flex items-start gap-3 overflow-hidden rounded-card border border-line border-l-2 bg-surface px-3.5 py-3 text-sm shadow-overlay",
              isLeaving
                ? "animate-[toast-out_200ms_ease-in_forwards] motion-reduce:hidden"
                : "animate-fade-up motion-reduce:animate-none",
              meta.accent,
            )}
          >
            <span className={cn("mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full", meta.chip)}>
              <Icon size={13} aria-hidden="true" />
            </span>
            <span className="min-w-0 flex-1 break-words pt-0.5 text-ink">{item.message}</span>
            {item.action && (
              <button
                type="button"
                className="shrink-0 rounded px-1.5 py-1 text-xs font-semibold text-brand-strong underline-offset-2 transition-colors hover:bg-brand-soft/60 hover:underline"
                onClick={() => {
                  item.action?.onClick();
                  dismiss(item.id);
                }}
              >
                {item.action.label}
              </button>
            )}
            <button
              type="button"
              aria-label={t("ui.dismiss")}
              className="grid h-8 w-8 shrink-0 place-items-center rounded text-muted transition-colors hover:bg-canvas hover:text-ink"
              onClick={() => dismiss(item.id)}
            >
              <X size={13} aria-hidden="true" />
            </button>
            {/* Lifetime bar mirrors the auto-dismiss timeout. */}
            {!isLeaving && (
              <span
                aria-hidden="true"
                className={cn(
                  "absolute inset-x-0 bottom-0 h-0.5 origin-left animate-[toast-life_linear_forwards] motion-reduce:hidden",
                  meta.bar,
                )}
                style={{ animationDuration: `${TOAST_MS}ms` }}
              />
            )}
          </div>
        );
      })}
      {hiddenCount > 0 && (
        <button
          type="button"
          onClick={() => setExpanded(true)}
          className="justify-self-end rounded-full border border-line bg-surface px-3 py-1 text-xs font-medium text-muted shadow-card transition-colors hover:text-ink"
        >
          {t("ui.moreToasts", { count: hiddenCount })}
        </button>
      )}
      {expanded && toasts.length > MAX_VISIBLE && (
        <button
          type="button"
          onClick={() => setExpanded(false)}
          className="justify-self-end rounded-full border border-line bg-surface px-3 py-1 text-xs font-medium text-muted shadow-card transition-colors hover:text-ink"
        >
          {t("ui.showLess")}
        </button>
      )}
    </div>
  );
}
