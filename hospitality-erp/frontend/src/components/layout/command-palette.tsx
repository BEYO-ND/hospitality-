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
  const filtered = query
    ? items.filter((item) => item.label.toLowerCase().includes(query.toLowerCase()))
    : items;

  function choose(id: string) {
    onSelect(id);
    setOpen(false);
    setQuery("");
  }

  return (
    <Modal open={open} onClose={() => setOpen(false)} title="Command palette">
      <Input
        ref={inputRef}
        placeholder="Jump to a page..."
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === "Enter" && filtered[0]) {
            event.preventDefault();
            choose(filtered[0].id);
          }
        }}
      />
      <ul className="mt-3 max-h-72 overflow-y-auto">
        {filtered.map((item) => {
          const Icon = item.icon;
          return (
            <li key={item.id}>
              <button
                type="button"
                onClick={() => choose(item.id)}
                className="flex w-full items-center justify-between rounded-control px-2 py-1.5 text-left text-sm hover:bg-canvas"
              >
                <span className="flex items-center gap-2">
                  {Icon && <Icon size={16} aria-hidden="true" />}
                  {item.label}
                </span>
                <span className="text-xs text-muted">{item.group}</span>
              </button>
            </li>
          );
        })}
        {filtered.length === 0 && <li className="px-2 py-1.5 text-sm text-muted">No matches</li>}
      </ul>
    </Modal>
  );
}
