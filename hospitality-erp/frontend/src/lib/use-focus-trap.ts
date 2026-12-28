import { useEffect, useRef } from "react";

const FOCUSABLE = 'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])';

/** Stack of mounted traps so only the topmost overlay reacts to Escape and Tab. */
const activeTraps: symbol[] = [];

/**
 * Keeps focus inside a dialog panel while it is open, closes it on Escape and
 * restores focus to the trigger on unmount. One implementation for Modal and Drawer.
 */
export function useFocusTrap(
  open: boolean,
  panelRef: React.RefObject<HTMLElement | null>,
  onClose: () => void,
  closeOnEscape = true,
): void {
  const previouslyFocused = useRef<HTMLElement | null>(null);
  // Keep the latest callback without making it an effect dependency: a new
  // identity would re-run the effect and steal focus from inside the dialog.
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!open) {
      return;
    }
    const token = Symbol("focus-trap");
    activeTraps.push(token);
    previouslyFocused.current = document.activeElement as HTMLElement | null;
    panelRef.current?.focus();

    function onKeyDown(event: KeyboardEvent) {
      if (activeTraps[activeTraps.length - 1] !== token) {
        return;
      }
      if (event.key === "Escape") {
        if (closeOnEscape) {
          event.stopPropagation();
          onCloseRef.current();
        }
        return;
      }
      if (event.key !== "Tab" || !panelRef.current) {
        return;
      }
      const focusable = Array.from(panelRef.current.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(
        (element) =>
          !element.hasAttribute("disabled") &&
          element.getAttribute("aria-hidden") !== "true" &&
          !element.closest("[hidden]"),
      );
      if (focusable.length === 0) {
        event.preventDefault();
        return;
      }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (!panelRef.current.contains(document.activeElement)) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
        return;
      }
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }

    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      const index = activeTraps.indexOf(token);
      if (index !== -1) {
        activeTraps.splice(index, 1);
      }
      if (previouslyFocused.current?.isConnected) {
        previouslyFocused.current.focus();
      }
    };
  }, [open, panelRef, closeOnEscape]);
}
