import type { LucideIcon } from "lucide-react";
import { ArrowDownRight, ArrowUpRight } from "lucide-react";
import { formatPercent } from "../../lib/format";
import { cn } from "../../lib/utils";

type Tone = "brand" | "accent" | "danger";

const tones: Record<Tone, { chip: string; bar: string; spark: string }> = {
  brand: { chip: "bg-brand-soft text-brand-strong", bar: "bg-brand", spark: "text-brand" },
  accent: { chip: "bg-accent-soft text-warning", bar: "bg-accent", spark: "text-accent" },
  danger: { chip: "bg-danger/10 text-danger", bar: "bg-danger", spark: "text-danger" },
};

/** Tiny inline trend line - no chart library needed for a 7-point series. */
function Sparkline({ values, className }: { values: number[]; className?: string }) {
  if (values.length < 2) {
    return null;
  }
  const max = Math.max(...values);
  const min = Math.min(...values);
  const span = max - min || 1;
  const points = values
    .map((value, index) => `${(index / (values.length - 1)) * 100},${26 - ((value - min) / span) * 22}`)
    .join(" ");
  const area = `0,30 ${points} 100,30`;
  return (
    <svg viewBox="0 0 100 30" preserveAspectRatio="none" aria-hidden="true" className={cn("h-8 w-full", className)}>
      <polygon points={area} fill="currentColor" opacity="0.1" />
      <polyline
        points={points}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.75"
        strokeLinecap="round"
        strokeLinejoin="round"
        vectorEffect="non-scaling-stroke"
      />
    </svg>
  );
}

interface Props {
  label: string;
  value: React.ReactNode;
  hint?: string;
  icon?: LucideIcon;
  tone?: Tone;
  /** Optional 7-day series rendered as a sparkline. */
  trend?: number[];
  /** Percentage change against a comparison period. */
  change?: { value: number; period?: string };
  onClick?: () => void;
}

/** KPI card using the orange / yellow / black theme indicators. */
export function StatCard({ label, value, hint, icon: Icon, tone = "brand", trend, change, onClick }: Props) {
  const Tag = onClick ? "button" : "div";
  return (
    <Tag
      type={onClick ? "button" : undefined}
      onClick={onClick}
      className={cn(
        "group card-lift relative overflow-hidden rounded-card border border-line bg-surface p-5 text-left shadow-card",
        onClick && "cursor-pointer transition-colors hover:border-brand/30 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/40",
      )}
    >
      <span aria-hidden="true" className={cn("absolute inset-x-0 top-0 h-1", tones[tone].bar)} />
      <div
        aria-hidden="true"
        className={cn(
          "pointer-events-none absolute -right-8 -top-8 h-24 w-24 rounded-full opacity-0 blur-2xl transition-opacity duration-300 group-hover:opacity-100",
          tone === "brand" && "bg-brand/10",
          tone === "accent" && "bg-accent/15",
          tone === "danger" && "bg-danger/10",
        )}
      />
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="type-caption uppercase tracking-[0.16em]">{label}</p>
          <p className="mt-2 truncate font-display text-3xl font-semibold leading-none tracking-tight text-ink tabular-nums">
            {value}
          </p>
          <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
            {change && (
              <span
                className={cn(
                  "inline-flex items-center gap-0.5 rounded-full px-1.5 py-0.5 text-[11px] font-semibold tabular-nums",
                  change.value > 0
                    ? "bg-brand-soft text-brand-strong"
                    : change.value < 0
                      ? "bg-danger/10 text-danger"
                      : "bg-canvas text-muted",
                )}
              >
                {change.value > 0 && <ArrowUpRight size={11} aria-hidden="true" />}
                {change.value < 0 && <ArrowDownRight size={11} aria-hidden="true" />}
                {change.value > 0 ? "+" : ""}
                {formatPercent(change.value)}
              </span>
            )}
            {change?.period && <span className="text-[11px] text-muted">{change.period}</span>}
            {hint && <span className="text-xs text-muted">{hint}</span>}
          </div>
        </div>
        {Icon && (
          <span
            className={cn(
              "grid h-10 w-10 shrink-0 place-items-center rounded-2xl ring-1 ring-black/5 transition-transform duration-300 group-hover:-translate-y-0.5 group-hover:scale-105",
              tones[tone].chip,
            )}
          >
            <Icon size={17} aria-hidden="true" />
          </span>
        )}
      </div>
      {trend && <Sparkline values={trend} className={cn("mt-4", tones[tone].spark)} />}
    </Tag>
  );
}
