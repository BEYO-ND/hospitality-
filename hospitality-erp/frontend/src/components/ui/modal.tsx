import { X } from "lucide-react";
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
  /** When false, hides close/backdrop dismissal and Escape so a choice is required. */
  dismissible?: boolean;
  /** Extra classes for the dialog panel (e.g. to widen it). */
  panelClassName?: string;
}

export function Modal({
  open,
  onClose,
  title,
  children,
  footer,
  placement = "center",
  dismissible = true,
  panelClassName,
}: ModalProps) {
  const panelRef = useRef<HTMLDivElement>(null);
  const titleId = useId();
  useFocusTrap(open, panelRef, onClose, dismissible);

  if (!open) {
    return null;
  }

  return createPortal(
    <div
      className={cn(
        "fixed inset-0 z-40 flex animate-fade-in motion-reduce:animate-none bg-deep/50 backdrop-blur-sm",
        placement === "bottom" ? "items-end justify-center sm:items-center sm:p-4" : "items-center justify-center p-4",
      )}
    >
      {dismissible ? (
        <button
          type="button"
          aria-label={t("ui.dismissDialog")}
          tabIndex={-1}
          className="absolute inset-0 h-full w-full cursor-default"
          onClick={onClose}
        />
      ) : (
        <div aria-hidden="true" className="absolute inset-0" />
      )}
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        className={cn(
          "relative z-10 flex w-full flex-col border border-line/80 bg-surface p-5 shadow-overlay outline-none motion-reduce:animate-none sm:p-6",
          "max-h-[calc(100dvh-2rem)]",
          placement === "bottom"
            ? "max-w-none animate-[sheet-up_280ms_cubic-bezier(0.22,1,0.36,1)] motion-reduce:animate-none rounded-t-[1.25rem] border-b-0 pb-[calc(1.5rem+env(safe-area-inset-bottom))] sm:max-w-lg sm:animate-scale-in sm:rounded-card sm:border-b sm:pb-6"
            : "max-w-lg animate-scale-in rounded-card motion-reduce:animate-none",
          panelClassName,
        )}
      >
        <div className="flex items-start justify-between gap-4 border-b border-line/70 pb-4">
          <h2 id={titleId} className="type-heading text-ink">
            {title}
          </h2>
          {dismissible && (
            <button
              type="button"
              aria-label={t("ui.closeDialog")}
              onClick={onClose}
              className="-mr-2 -mt-1 inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-muted transition-colors hover:bg-canvas hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
            >
              <X size={16} aria-hidden="true" />
            </button>
          )}
        </div>
        {children && <div className="mt-4 min-h-0 overflow-y-auto text-sm text-ink">{children}</div>}
        {footer && (
          <div className="mt-6 flex shrink-0 flex-wrap items-center justify-end gap-2 border-t border-line/70 pt-4">
            {footer}
          </div>
        )}
      </div>
    </div>,
    document.body,
  );
}
