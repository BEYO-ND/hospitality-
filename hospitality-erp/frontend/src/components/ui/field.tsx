interface FieldProps {
  label: string;
  hint?: string;
  error?: string;
  children: React.ReactNode;
}

/** Unified form field: label, control, optional hint or error message. */
export function Field({ label, hint, error, children }: FieldProps) {
  return (
    <label className="grid gap-1 text-sm font-medium">
      {label}
      {children}
      {error ? (
        <span role="alert" className="text-xs font-normal text-danger">
          {error}
        </span>
      ) : (
        hint && <span className="text-xs font-normal text-muted">{hint}</span>
      )}
    </label>
  );
}
