import { forwardRef, useState } from "react";
import { Input } from "./input";

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export const UuidInput = forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ value, onChange, ...props }, ref) => {
    const [text, setText] = useState(value !== undefined ? String(value) : "");
    const current = value !== undefined ? String(value) : text;
    const invalid = current.length > 0 && !UUID_RE.test(current);
    return (
      <div className="grid gap-1">
        <Input
          ref={ref}
          value={current}
          aria-invalid={invalid || undefined}
          className={invalid ? "border-danger focus:border-danger focus:ring-danger/20" : undefined}
          onChange={(event) => {
            setText(event.target.value);
            onChange?.(event);
          }}
          {...props}
        />
        {invalid && (
          <span role="alert" className="text-xs text-danger">
            Not a valid UUID
          </span>
        )}
      </div>
    );
  },
);
UuidInput.displayName = "UuidInput";
