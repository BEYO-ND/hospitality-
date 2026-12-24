import { useId, useRef } from "react";
import { createPortal } from "react-dom";
import { useFocusTrap } from "../../lib/use-focus-trap";
import { cn } from "../../lib/utils";
import { t } from "../../i18n/messages";

interface ModalProps {
  open: boolean;
  onClose: () => void;
  title: string;
  children?: React.ReactNode;
  footer?: React.ReactNode;
  /** On small screens "bottom" renders a sheet anchored to the bottom edge. */
  placement?: "center" | "bottom";
}

export function Modal({ open, onClose, title, children, footer, placement = "center" }: ModalProps) {
  const panelRef = useRef<HTMLDivElement>(null);
  const titleId = useId();
  useFocusTrap(open, panelRef, onClose);

  if (!open) {
    return null;
  }

  return createPortal(
    <div
      className={cn(
        "fixed inset-0 z-40 flex animate-fade-in motion-reduce:animate-none bg-ink/45 backdrop-blur-sm",
        placement === "bottom" ? "items-end justify-center sm:items-center sm:p-4" : "items-center justify-center p-4",
      )}
    >
      <button
        type="button"
        aria-label={t("ui.closeDialog")}
        tabIndex={-1}
        className="absolute inset-0 h-full w-full cursor-default"
        onClick={onClose}
      />
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        className={cn(
          "relative z-10 w-full border border-line/80 bg-surface p-6 shadow-overlay outline-none motion-reduce:animate-none",
          placement === "bottom"
            ? "max-w-none animate-[sheet-up_280ms_cubic-bezier(0.22,1,0.36,1)] motion-reduce:animate-none rounded-t-[1.25rem] border-b-0 pb-[calc(1.5rem+env(safe-area-inset-bottom))] sm:max-w-lg sm:animate-scale-in sm:rounded-[1.25rem] sm:border-b sm:pb-6"
            : "max-w-lg animate-scale-in rounded-[1.25rem] motion-reduce:animate-none",
        )}
      >
        <h2 id={titleId} className="type-heading text-ink">
          {title}
        </h2>
        {children && <div className="mt-3 text-sm text-ink">{children}</div>}
        {footer && <div className="mt-6 flex justify-end gap-2">{footer}</div>}
      </div>
    </div>,
    document.body,
  );
}
