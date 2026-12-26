import { Loader2 } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";
import { cn } from "../../lib/utils";
import { t } from "../../i18n/messages";
import { Input } from "./input";

export interface ComboboxOption {
  value: string;
  label: string;
}

interface Props {
  options: ComboboxOption[];
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  id?: string;
  /** When provided, options are filtered remotely: local filtering is skipped. */
  onSearch?: (query: string) => void;
  /** Remote results are still loading. */
  loading?: boolean;
  /** Remote search failed. */
  error?: string;
  /** Message/action shown when no options are available. */
  emptyMessage?: string;
  emptyAction?: React.ReactNode;
}

/** Searchable single-select for long id lists, local or remote. */
export function Combobox({
  options,
  value,
  onChange,
  placeholder = "Search...",
  id,
  onSearch,
  loading = false,
  error,
  emptyMessage,
  emptyAction,
}: Props) {
  const generatedId = useId();
  const controlId = id ?? generatedId;
  const listId = `${controlId}-listbox`;
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [highlight, setHighlight] = useState(0);
  const containerRef = useRef<HTMLDivElement>(null);

  const selected = options.find((option) => option.value === value);
  // With onSearch the caller owns filtering, so options are shown as given.
  const filtered =
    onSearch || !query ? options : options.filter((option) => option.label.toLowerCase().includes(query.toLowerCase()));

  useEffect(() => {
    if (!open) {
      return;
    }
    function onPointerDown(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onPointerDown);
    return () => document.removeEventListener("mousedown", onPointerDown);
  }, [open]);

  function choose(option: ComboboxOption) {
    onChange(option.value);
    setQuery("");
    setOpen(false);
  }

  return (
    <div ref={containerRef} className="relative">
      <Input
        id={controlId}
        role="combobox"
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={
          open && filtered[highlight] ? `${controlId}-opt-${filtered[highlight].value}` : undefined
        }
        placeholder={selected ? selected.label : placeholder}
        value={query}
        onFocus={() => setOpen(true)}
        onChange={(event) => {
          setQuery(event.target.value);
          onSearch?.(event.target.value);
          setOpen(true);
          setHighlight(0);
        }}
        onKeyDown={(event) => {
          if (event.key === "ArrowDown") {
            event.preventDefault();
            setOpen(true);
            setHighlight((current) => Math.min(current + 1, Math.max(filtered.length - 1, 0)));
          } else if (event.key === "ArrowUp") {
            event.preventDefault();
            setHighlight((current) => Math.max(current - 1, 0));
          } else if (event.key === "Enter" && open && filtered[highlight]) {
            event.preventDefault();
            choose(filtered[highlight]);
          } else if (event.key === "Escape") {
            setOpen(false);
          }
        }}
      />
      {loading && (
        <Loader2
          size={14}
          aria-hidden="true"
          className="pointer-events-none absolute right-3 top-2.5 animate-spin text-muted"
        />
      )}
      {open && (
        <ul
          role="listbox"
          id={listId}
          className="absolute z-20 mt-1 max-h-60 w-full overflow-y-auto rounded-control border border-line bg-surface py-1 shadow-overlay"
        >
          {loading && (
            <li className="flex items-center gap-2 px-3 py-2 text-sm text-muted">
              <Loader2 size={12} aria-hidden="true" className="animate-spin" />
              {t("ui.searching")}
            </li>
          )}
          {!loading && error && (
            <li role="alert" className="px-3 py-2 text-sm text-danger">
              {error}
            </li>
          )}
          {!loading && !error && filtered.length === 0 && (
            <li className="px-3 py-2 text-sm text-muted">
              <div className="grid gap-1">
                <span>{options.length === 0 && !onSearch ? (emptyMessage ?? "No options available. Create one first.") : (emptyMessage && options.length === 0 ? emptyMessage : t("ui.noMatches"))}</span>
                {options.length === 0 && !onSearch && emptyAction ? <div>{emptyAction}</div> : null}
              </div>
            </li>
          )}
          {filtered.map((option, index) => (
            <li
              key={option.value}
              id={`${controlId}-opt-${option.value}`}
              role="option"
              aria-selected={option.value === value}
              onMouseDown={(event) => {
                event.preventDefault();
                choose(option);
              }}
              onMouseEnter={() => setHighlight(index)}
              className={cn(
                "cursor-pointer px-3 py-1.5 text-sm text-ink",
                index === highlight && "bg-canvas",
                option.value === value && "font-medium text-brand-strong",
              )}
            >
              {option.label}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
