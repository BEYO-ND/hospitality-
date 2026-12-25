import { useState } from "react";
import { currencySymbol, formatAmount, normalizeAmount } from "../../lib/format";
import { cn } from "../../lib/utils";
import { Input } from "./input";

interface Props extends Omit<React.InputHTMLAttributes<HTMLInputElement>, "value" | "onChange"> {
  value: string;
  onChange: (value: string) => void;
  currency?: string;
}

/**
 * Money input that keeps a raw decimal string in form state while editing and
 * shows a grouped amount when idle. Values are normalized on blur.
 */
export function MoneyInput({ value, onChange, currency = "LKR", className, onFocus, onBlur, ...props }: Props) {
  const [editing, setEditing] = useState(false);
  return (
    <div className="relative">
      <span
        aria-hidden="true"
        className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-sm font-medium text-muted"
      >
        {currencySymbol(currency)}
      </span>
      <Input
        inputMode="decimal"
        className={cn("pl-12 text-right tabular-nums", className)}
        value={editing ? value : formatAmount(value)}
        onChange={(event) => onChange(event.target.value.replace(/[^\d.]/g, ""))}
        onFocus={(event) => {
          setEditing(true);
          onFocus?.(event);
        }}
        onBlur={(event) => {
          setEditing(false);
          onChange(normalizeAmount(value));
          onBlur?.(event);
        }}
        {...props}
      />
    </div>
  );
}
