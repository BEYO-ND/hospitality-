import { StatusBadge } from "./badge";
import { cn } from "../../lib/utils";

interface Props {
  statuses: string[];
  className?: string;
}

export function StatusLegend({ statuses, className }: Props) {
  const unique = [...new Set(statuses.filter(Boolean))];
  if (unique.length === 0) return null;
  return (
    <div className={cn("flex flex-wrap items-center gap-2 text-xs text-muted", className)} aria-label="Status legend">
      <span className="font-medium">Statuses:</span>
      {unique.map((status) => (
        <span key={status} className="inline-flex items-center gap-1.5">
          <StatusBadge status={status} />
        </span>
      ))}
    </div>
  );
}
