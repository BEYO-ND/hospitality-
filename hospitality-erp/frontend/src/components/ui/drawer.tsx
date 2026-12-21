import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { X } from "lucide-react";
import { Button } from "./button";
import { t } from "../../i18n/messages";

interface Props {
  open: boolean;
  onClose: () => void;
  title: string;
  children?: React.ReactNode;
  footer?: React.ReactNode;
}

export function Drawer({ open, onClose, title, children, footer }: Props) {
  const panelRef = useRef<HTMLDivElement>(null);
  const previouslyFocused = useRef<HTMLElement | null>(null);
  // Keep the latest callback without making it an effect dependency: a new
  // identity would re-run the effect and steal focus from inside the dialog.
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!open) {
      return;
    }
    previouslyFocused.current = document.activeElement as HTMLElement | null;
    panelRef.current?.focus();
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onCloseRef.current();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      previouslyFocused.current?.focus();
    };
  }, [open]);

  if (!open) {
    return null;
  }

  return createPortal(
    <div className="fixed inset-0 z-40 flex justify-end">
      <button
        type="button"
        aria-label="Dismiss panel"
        className="absolute inset-0 animate-fade-in bg-ink/40 backdrop-blur-sm"
        onClick={onClose}
      />
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="drawer-title"
        tabIndex={-1}
        className="relative z-10 flex h-full w-full max-w-md animate-[slide-in-right_250ms_ease-out] flex-col gap-4 overflow-y-auto border-l border-line bg-surface p-6 text-ink shadow-overlay outline-none motion-reduce:animate-none"
      >
        <div className="flex items-center justify-between gap-4">
          <h2 id="drawer-title" className="type-heading">
            {title}
          </h2>
          <Button variant="ghost" aria-label={t("ui.closePanel")} onClick={onClose}>
            <X size={16} />
          </Button>
        </div>
        <div className="flex-1 text-sm">{children}</div>
        {footer && <div className="flex justify-end gap-2 border-t border-line pt-4">{footer}</div>}
      </div>
    </div>,
    document.body,
  );
}
