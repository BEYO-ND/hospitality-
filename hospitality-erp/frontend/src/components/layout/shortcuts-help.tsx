import { useEffect, useState } from "react";
import { Modal } from "../ui/modal";
import { t } from "../../i18n/messages";

const SHORTCUTS: [string, string][] = [
  ["Ctrl / Cmd + K", t("ui.shortcutPalette")],
  ["/", t("ui.shortcutSearch")],
  ["n", t("ui.shortcutNew")],
  ["Ctrl / Cmd + S", t("ui.shortcutSave")],
  ["?", t("ui.shortcutHelp")],
  ["Esc", t("ui.shortcutEscape")],
];

function isTyping(target: EventTarget | null): boolean {
  const element = target as HTMLElement | null;
  if (!element) {
    return false;
  }
  return ["INPUT", "TEXTAREA", "SELECT"].includes(element.tagName) || element.isContentEditable === true;
}

export function ShortcutsHelp() {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "?" && !isTyping(event.target)) {
        event.preventDefault();
        setOpen(true);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  return (
    <Modal open={open} onClose={() => setOpen(false)} title={t("ui.keyboardShortcuts")}>
      <dl className="grid gap-1">
        {SHORTCUTS.map(([keys, description]) => (
          <div
            key={keys}
            className="flex items-center justify-between gap-4 rounded-control px-1 py-1.5 odd:bg-canvas/60"
          >
            <dt>
              <kbd className="rounded-md border border-line bg-canvas px-2 py-0.5 font-mono text-[11px] font-medium text-ink shadow-[0_1px_0_rgb(var(--color-line))]">
                {keys}
              </kbd>
            </dt>
            <dd className="text-xs text-muted">{description}</dd>
          </div>
        ))}
      </dl>
    </Modal>
  );
}
