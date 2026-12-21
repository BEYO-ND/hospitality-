import { AlertCircle } from "lucide-react";

interface Props {
  errors: Record<string, { message?: string } | undefined>;
  /** Human labels per field name; falls back to the raw field name. */
  labels?: Record<string, string>;
  onJump?: (field: string) => void;
}

/** Form-level error summary with links that focus the invalid field. */
export function FormErrorSummary({ errors, labels = {}, onJump }: Props) {
  const entries = Object.entries(errors).filter(([, error]) => error?.message);
  if (entries.length === 0) {
    return null;
  }
  return (
    <div
      role="alert"
      className="animate-fade-up rounded-control border border-danger/25 bg-danger/5 px-3 py-2.5 text-sm motion-reduce:animate-none"
    >
      <p className="flex items-center gap-1.5 font-medium text-danger">
        <AlertCircle size={14} aria-hidden="true" />
        {entries.length === 1 ? "1 field needs attention" : `${entries.length} fields need attention`}
      </p>
      <ul className="mt-1 flex flex-wrap gap-x-4 gap-y-0.5">
        {entries.map(([name, error]) => (
          <li key={name}>
            <button
              type="button"
              className="text-danger/90 underline-offset-2 hover:underline"
              onClick={() => onJump?.(name)}
            >
              {labels[name] ?? name}: {error?.message}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
