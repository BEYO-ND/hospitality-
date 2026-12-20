import { Inbox } from "lucide-react";

interface EmptyStateProps {
  title: string;
  description?: string;
  action?: React.ReactNode;
}

export function EmptyState({ title, description, action }: EmptyStateProps) {
  return (
    <div className="grid justify-items-center gap-3 rounded-card border border-dashed border-line bg-canvas/40 px-6 py-12 text-center">
      <span className="grid h-11 w-11 place-items-center rounded-full bg-brand-soft text-brand-strong">
        <Inbox size={18} aria-hidden="true" />
      </span>
      <div className="grid gap-1">
        <p className="font-medium text-ink">{title}</p>
        {description && <p className="max-w-md text-sm text-muted">{description}</p>}
      </div>
      {action}
    </div>
  );
}
