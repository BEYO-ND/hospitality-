import { Search } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Input } from "../ui/input";
import { Modal } from "../ui/modal";
import type { NavGroup } from "./sidebar";

interface Props {
  groups: NavGroup[];
  onSelect: (id: string) => void;
}

export function CommandPalette({ groups, onSelect }: Props) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (open) {
      inputRef.current?.focus();
    }
  }, [open]);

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

  const items = groups.flatMap((group) => group.items.map((item) => ({ ...item, group: group.label })));
  const filtered = query ? items.filter((item) => item.label.toLowerCase().includes(query.toLowerCase())) : items;

  function choose(id: string) {
    onSelect(id);
    setOpen(false);
    setQuery("");
  }

  return (
    <Modal open={open} onClose={() => setOpen(false)} title="Command palette">
      <div className="relative">
        <Search
          size={15}
          aria-hidden="true"
          className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
        />
        <Input
          ref={inputRef}
          placeholder="Jump to a page..."
          className="pl-9"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && filtered[0]) {
              event.preventDefault();
              choose(filtered[0].id);
            }
          }}
        />
      </div>
      <ul className="mt-3 max-h-72 overflow-y-auto">
        {filtered.map((item) => {
          const Icon = item.icon;
          return (
            <li key={item.id}>
              <button
                type="button"
                onClick={() => choose(item.id)}
                className="flex w-full items-center justify-between rounded-control px-2 py-1.5 text-left text-sm transition-colors hover:bg-brand-soft/60 focus-visible:bg-brand-soft/60"
              >
                <span className="flex items-center gap-2.5">
                  {Icon && (
                    <span className="grid h-6 w-6 place-items-center rounded-md bg-canvas text-muted">
                      <Icon size={14} aria-hidden="true" />
                    </span>
                  )}
                  {item.label}
                </span>
                <span className="text-[10px] font-medium uppercase tracking-wide text-muted">{item.group}</span>
              </button>
            </li>
          );
        })}
        {filtered.length === 0 && (
          <li className="grid justify-items-center gap-1 px-2 py-6 text-center text-sm text-muted">
            <Search size={16} aria-hidden="true" className="opacity-50" />
            No matches for "{query}"
          </li>
        )}
      </ul>
      <div className="mt-3 flex items-center gap-3 border-t border-line pt-3 text-[11px] text-muted">
        <span>
          <kbd className="rounded border border-line bg-canvas px-1 font-mono">Enter</kbd> to open
        </span>
        <span>
          <kbd className="rounded border border-line bg-canvas px-1 font-mono">Esc</kbd> to close
        </span>
      </div>
    </Modal>
  );
}
