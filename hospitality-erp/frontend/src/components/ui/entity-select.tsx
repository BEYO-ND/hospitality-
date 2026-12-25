import { useMemo, useState } from "react";
import { Input } from "./input";
import { t } from "../../i18n/messages";

export interface EntityOption {
  value: string;
  label: string;
  description?: string;
}

interface Props {
  label: string;
  options: EntityOption[];
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  disabled?: boolean;
  /** Show a text filter when there are more options than this. Defaults to 8. */
  searchThreshold?: number;
  /** Optional message shown when there are no options. */
  emptyMessage?: string;
  /** Optional action (button/link) shown when there are no options. */
  emptyAction?: React.ReactNode;
}

/** Searchable dropdown using human-readable labels instead of technical IDs. */
export function EntitySelect({
  label,
  options,
  value,
  onChange,
  placeholder,
  disabled,
  searchThreshold = 8,
  emptyMessage,
  emptyAction,
}: Props) {
  const [query, setQuery] = useState("");
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options;
    return options.filter((o) => `${o.label} ${o.description ?? ""}`.toLowerCase().includes(q));
  }, [options, query]);

  const hasOptions = options.length > 0;
  const noMatches = hasOptions && filtered.length === 0;

  return (
    <div className="grid gap-1">
      {options.length > searchThreshold && (
        <Input
          aria-label={t("entitySelect.filter", { label })}
          placeholder={t("entitySelect.filter", { label })}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          disabled={disabled || !hasOptions}
        />
      )}
      <select
        aria-label={label}
        className="min-h-11 w-full rounded-control border border-line bg-surface px-3 py-2 text-sm text-ink shadow-sm outline-none transition-all duration-200 hover:border-muted/40 focus:border-brand focus:ring-4 focus:ring-brand/15 disabled:cursor-not-allowed disabled:opacity-60 sm:min-h-0"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled || !hasOptions}
      >
        <option value="">
          {!hasOptions
            ? (emptyMessage ?? `No ${label.toLowerCase()} available`)
            : noMatches
              ? "No matches"
              : (placeholder ?? t("entitySelect.choose"))}
        </option>
        {filtered.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
            {option.description ? ` — ${option.description}` : ""}
          </option>
        ))}
      </select>
      {!hasOptions && (
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
          <span>{emptyMessage ?? "Create this record first, then select it here."}</span>
          {emptyAction}
        </div>
      )}
    </div>
  );
}
