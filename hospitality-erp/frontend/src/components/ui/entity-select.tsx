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
}

/** Searchable dropdown using human-readable labels instead of technical IDs. */
export function EntitySelect({ label, options, value, onChange, placeholder, disabled, searchThreshold = 8 }: Props) {
  const [query, setQuery] = useState("");
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options;
    return options.filter((o) => `${o.label} ${o.description ?? ""}`.toLowerCase().includes(q));
  }, [options, query]);

  return (
    <div className="grid gap-1">
      {options.length > searchThreshold && (
        <Input
          aria-label={t("entitySelect.filter", { label })}
          placeholder={t("entitySelect.filter", { label })}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          disabled={disabled}
        />
      )}
      <select
        aria-label={label}
        className="w-full rounded-control border border-line bg-surface px-3 py-2 text-sm text-ink shadow-sm focus:outline-none focus:ring-2 focus:ring-brand"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
      >
        <option value="">{placeholder ?? t("entitySelect.choose")}</option>
        {filtered.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
            {option.description ? ` — ${option.description}` : ""}
          </option>
        ))}
      </select>
    </div>
  );
}
