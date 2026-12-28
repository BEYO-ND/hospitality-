import { useId, useRef } from "react";
import { createPortal } from "react-dom";
import { X } from "lucide-react";
import { useFocusTrap } from "../../lib/use-focus-trap";
import { Button } from "./button";
import { t } from "../../i18n/messages";

interface Props {
  open: boolean;
  onClose: () => void;
  title: string;
  children?: React.ReactNode;
  footer?: React.ReactNode;
  dismissible?: boolean;
}

export function Drawer({ open, onClose, title, children, footer, dismissible = true }: Props) {
  const panelRef = useRef<HTMLDivElement>(null);
  const titleId = useId();
  useFocusTrap(open, panelRef, onClose, dismissible);

  if (!open) {
    return null;
  }

  return createPortal(
    <div className="fixed inset-0 z-40 flex justify-end">
      {dismissible ? (
        <button
          type="button"
          aria-label={t("ui.dismissPanel")}
          className="absolute inset-0 animate-fade-in motion-reduce:animate-none bg-deep/45 backdrop-blur-sm"
          onClick={onClose}
        />
      ) : (
        <div aria-hidden="true" className="absolute inset-0 bg-deep/45 backdrop-blur-sm" />
      )}
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        className="relative z-10 flex h-full w-full max-w-md animate-[slide-in-right_250ms_ease-out] flex-col gap-4 overflow-y-auto border-l border-line bg-surface p-6 text-ink shadow-overlay outline-none motion-reduce:animate-none"
      >
        <div className="flex items-center justify-between gap-4 border-b border-line/70 pb-4">
          <h2 id={titleId} className="type-heading text-ink">
            {title}
          </h2>
          {dismissible && (
            <Button
              variant="ghost"
              className="h-11 min-h-11 w-11 shrink-0 p-0"
              aria-label={t("ui.closePanel")}
              onClick={onClose}
            >
              <X size={16} aria-hidden="true" />
            </Button>
          )}
        </div>
        <div className="flex-1 text-sm">{children}</div>
        {footer && <div className="flex flex-wrap items-center justify-end gap-2 border-t border-line pt-4">{footer}</div>}
      </div>
    </div>,
    document.body,
  );
}
