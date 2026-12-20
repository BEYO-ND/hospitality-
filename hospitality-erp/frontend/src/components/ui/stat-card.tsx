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
    <div className="card-lift relative overflow-hidden rounded-card border border-line bg-surface p-4 shadow-card">
      <span aria-hidden="true" className={cn("absolute inset-x-0 top-0 h-0.5", tones[tone].bar)} />
      <div className="flex items-center justify-between gap-2">
        <p className="text-[11px] font-semibold uppercase tracking-[0.1em] text-muted">{label}</p>
        {Icon && (
          <span className={cn("grid h-8 w-8 place-items-center rounded-full", tones[tone].chip)}>
            <Icon size={15} aria-hidden="true" />
          </span>
        )}
      </div>
      <p className="mt-2 font-display text-2xl font-semibold tracking-tight text-ink">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}
    </div>
  );
}
