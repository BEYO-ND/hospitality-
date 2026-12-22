import type { LucideIcon } from "lucide-react";
import { Search } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { fuzzyMatch, type FuzzyMatch } from "../../lib/fuzzy";
import { t } from "../../i18n/messages";
import { ICON } from "../../lib/icons";
import { cn } from "../../lib/utils";
import { Input } from "../ui/input";
import { Modal } from "../ui/modal";
import type { NavGroup } from "./sidebar";

export interface PaletteAction {
  id: string;
  label: string;
  icon?: LucideIcon;
  run: () => void;
}

interface Props {
  groups: NavGroup[];
  onSelect: (id: string) => void;
  /** Things the palette can do, not just pages it can open. */
  actions?: PaletteAction[];
}

interface Entry {
  id: string;
  label: string;
  icon?: LucideIcon;
  group: string;
  run: () => void;
}

function Highlight({ text, indices }: { text: string; indices: number[] }) {
  if (indices.length === 0) {
    return <span>{text}</span>;
  }
  const matched = new Set(indices);
  // One wrapper element: per-character nodes would each become a flex item
  // and the parent's gap would space the letters apart.
  return (
    <span>
      {[...text].map((char, index) =>
        matched.has(index) ? (
          <mark key={index} className="bg-transparent font-semibold text-brand-strong">
            {char}
          </mark>
        ) : (
          <span key={index}>{char}</span>
        ),
      )}
    </span>
  );
}

export function CommandPalette({ groups, onSelect, actions = [] }: Props) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (open) {
      inputRef.current?.focus();
    }
  }, [open]);

  useEffect(() => {
    setActiveIndex(0);
  }, [query, open]);

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setOpen((value) => !value);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const entries: Entry[] = [
    ...groups.flatMap((group) =>
      group.items.map((item) => ({
        id: item.id,
        label: item.label,
        icon: item.icon,
        group: group.label,
        run: () => onSelect(item.id),
      })),
    ),
    ...actions.map((action) => ({
      id: action.id,
      label: action.label,
      icon: action.icon,
      group: "Action",
      run: action.run,
    })),
  ];

  type Scored = { entry: Entry; match: FuzzyMatch };
  const filtered: Scored[] = entries
    .map((entry) => ({ entry, match: fuzzyMatch(entry.label, query) }))
    .filter((scored): scored is Scored => scored.match !== null)
    .sort((a, b) => (query.trim() ? a.match.score - b.match.score : 0));

  function choose(scored: Scored) {
    scored.entry.run();
    setOpen(false);
    setQuery("");
  }

  const active = Math.min(activeIndex, Math.max(filtered.length - 1, 0));

  return (
    <Modal open={open} onClose={() => setOpen(false)} title={t("palette.title")}>
      <div className="relative">
        <Search
          size={ICON.sm}
          aria-hidden="true"
          className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
        />
        <Input
          ref={inputRef}
          placeholder={t("palette.placeholder")}
          className="pl-9"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "ArrowDown") {
              event.preventDefault();
              setActiveIndex(Math.min(active + 1, filtered.length - 1));
            } else if (event.key === "ArrowUp") {
              event.preventDefault();
              setActiveIndex(Math.max(active - 1, 0));
            } else if (event.key === "Enter" && filtered[active]) {
              event.preventDefault();
              choose(filtered[active]);
            }
          }}
        />
      </div>
      <ul className="mt-3 max-h-72 overflow-y-auto">
        {filtered.map(({ entry, match }, index) => {
          const Icon = entry.icon;
          return (
            <li key={entry.id}>
              <button
                type="button"
                aria-label={entry.label}
                aria-current={index === active ? "true" : undefined}
                onMouseEnter={() => setActiveIndex(index)}
                onClick={() => choose({ entry, match })}
                className={cn(
                  "flex w-full items-center justify-between rounded-control px-2 py-1.5 text-left text-sm transition-colors hover:bg-brand-soft/60 focus-visible:bg-brand-soft/60",
                  index === active && "bg-brand-soft/60",
                )}
              >
                <span className="flex items-center gap-2.5">
                  {Icon && (
                    <span className="grid h-6 w-6 place-items-center rounded-md bg-canvas text-muted">
                      <Icon size={ICON.sm} aria-hidden="true" />
                    </span>
                  )}
                  <Highlight text={entry.label} indices={match.indices} />
                </span>
                <span className="text-[10px] font-medium uppercase tracking-wide text-muted">{entry.group}</span>
              </button>
            </li>
          );
        })}
        {filtered.length === 0 && (
          <li className="grid justify-items-center gap-1 px-2 py-6 text-center text-sm text-muted">
            <Search size={ICON.md} aria-hidden="true" className="opacity-50" />
            {t("palette.noMatches", { query })}
          </li>
        )}
      </ul>
      <div className="mt-3 flex items-center gap-3 border-t border-line pt-3 text-[11px] text-muted">
        <span>
          <kbd className="rounded border border-line bg-canvas px-1 font-mono">Enter</kbd> {t("palette.enterHint")}
        </span>
        <span>
          <kbd className="rounded border border-line bg-canvas px-1 font-mono">Esc</kbd> {t("palette.escHint")}
        </span>
      </div>
    </Modal>
  );
}
