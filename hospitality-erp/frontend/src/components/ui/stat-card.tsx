import type { LucideIcon } from "lucide-react";
import { cn } from "../../lib/utils";

type Tone = "brand" | "accent" | "danger";

const tones: Record<Tone, { chip: string; bar: string }> = {
  brand: { chip: "bg-brand-soft text-brand-strong", bar: "bg-brand" },
  accent: { chip: "bg-accent-soft text-warning", bar: "bg-accent" },
  danger: { chip: "bg-danger/10 text-danger", bar: "bg-danger" },
};

interface Props {
  label: string;
  value: React.ReactNode;
  hint?: string;
  icon?: LucideIcon;
  tone?: Tone;
}

/** White KPI card with a green / orange / red indicator, per the dashboard spec. */
export function StatCard({ label, value, hint, icon: Icon, tone = "brand" }: Props) {
  return (
    <div className="card-lift relative overflow-hidden rounded-card border border-line bg-surface p-5 shadow-card">
      <span aria-hidden="true" className={cn("absolute inset-x-0 top-0 h-1", tones[tone].bar)} />
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-muted">{label}</p>
          <p className="mt-2 truncate font-display text-3xl font-semibold leading-none tracking-tight text-ink">
            {value}
          </p>
          {hint && <p className="mt-1.5 text-xs text-muted">{hint}</p>}
        </div>
        {Icon && (
          <span className={cn("grid h-9 w-9 shrink-0 place-items-center rounded-full", tones[tone].chip)}>
            <Icon size={16} aria-hidden="true" />
          </span>
        )}
      </div>
    </div>
  );
}
