import { useEffect } from "react";

/**
 * Warns before a full page unload while a form has unsaved changes.
 * In-app hash navigation does not unload the page, so drafts or autosave
 * should cover that case.
 */
export function useUnsavedChanges(dirty: boolean): void {
  useEffect(() => {
    if (!dirty) {
      return;
    }
    function onBeforeUnload(event: BeforeUnloadEvent) {
      event.preventDefault();
    }
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => window.removeEventListener("beforeunload", onBeforeUnload);
  }, [dirty]);
}
