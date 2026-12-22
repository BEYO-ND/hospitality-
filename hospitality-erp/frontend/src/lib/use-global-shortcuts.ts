import { useEffect } from "react";

function isTyping(target: EventTarget | null): boolean {
  const element = target as HTMLElement | null;
  if (!element) {
    return false;
  }
  return ["INPUT", "TEXTAREA", "SELECT"].includes(element.tagName) || element.isContentEditable === true;
}

/**
 * Global keyboard shortcuts: `/` search, `n` new, `Ctrl/Cmd+S` save,
 * `Esc` close/blur. Returns true when the event was handled.
 */
export function runShortcut(event: KeyboardEvent): boolean {
  const target = event.target as HTMLElement | null;
  const typing = isTyping(event.target);

  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "s") {
    const form = target?.closest?.("form");
    if (form instanceof HTMLFormElement) {
      event.preventDefault();
      form.requestSubmit();
      return true;
    }
    return false;
  }

  if (typing) {
    if (event.key === "Escape") {
      target?.blur();
      return true;
    }
    return false;
  }

  if (event.key === "/") {
    const search = document.querySelector<HTMLElement>('input[aria-label="Search"]');
    if (search) {
      event.preventDefault();
      search.focus();
      return true;
    }
    return false;
  }

  if (event.key === "n") {
    const section = document.querySelector<HTMLElement>('[id^="new-"]');
    const control = section?.querySelector<HTMLElement>("input, select, textarea, button") ?? section;
    if (control) {
      event.preventDefault();
      control.focus();
      return true;
    }
    return false;
  }

  if (event.key === "Escape") {
    const openDetails = document.querySelector("details[open]");
    if (openDetails instanceof HTMLDetailsElement) {
      openDetails.open = false;
      return true;
    }
    (document.activeElement as HTMLElement | null)?.blur();
    return true;
  }

  return false;
}

/** Install the global shortcuts for the app shell. */
export function useGlobalShortcuts(): void {
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      runShortcut(event);
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);
}
