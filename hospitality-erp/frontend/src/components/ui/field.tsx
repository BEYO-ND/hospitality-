import { AlertCircle, Info } from "lucide-react";
import { cn } from "../../lib/utils";

interface FieldProps {
  label: string;
  hint?: string;
  error?: string;
  /** Long-form help shown in a popover behind an info button. */
  help?: string;
  children: React.ReactNode;
}

/**
 * Unified form field: label, control, optional hint or error message.
 * The label wraps the control so no id plumbing is needed.
 */
export function Field({ label, hint, error, help, children }: FieldProps) {
  return (
    <label
      className={cn(
        "grid gap-1 text-sm font-medium",
        error &&
          "[&_:is(input,select,textarea)]:border-danger/70 [&_:is(input,select,textarea)]:focus:border-danger [&_:is(input,select,textarea)]:focus:ring-danger/15",
      )}
    >
      <span className="flex items-center gap-1.5">
        {label}
        {help && <FieldHelp text={help} />}
      </span>
      {children}
      {error ? (
        <span role="alert" className="flex items-center gap-1 text-xs font-normal text-danger">
          <AlertCircle size={12} aria-hidden="true" />
          {error}
        </span>
      ) : (
        hint && <span className="text-xs font-normal text-muted">{hint}</span>
      )}
    </label>
  );
}

/**
 * Native disclosure: <details> is not a labelable element, so it does not
 * steal the field's label the way a nested <button> would.
 */
function FieldHelp({ text }: { text: string }) {
  return (
    <details className="relative inline-block">
      <summary
        aria-label="Show help"
        className="inline-flex h-4 w-4 cursor-pointer list-none items-center justify-center rounded-full text-muted transition-colors hover:bg-canvas hover:text-ink [&::-webkit-details-marker]:hidden"
      >
        <Info size={12} aria-hidden="true" />
      </summary>
      <span
        role="note"
        className="absolute left-0 top-5 z-20 w-56 animate-fade-in rounded-control border border-line bg-surface p-2 text-xs font-normal text-muted shadow-overlay motion-reduce:animate-none"
      >
        {text}
      </span>
    </details>
  );
}
