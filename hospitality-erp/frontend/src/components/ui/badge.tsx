import { cn } from "../../lib/utils";

type Variant = "default" | "success" | "warning" | "danger" | "info" | "muted";

/* Light tint background + strong text, using the orange/yellow/black system. */
const variants: Record<Variant, string> = {
  default: "bg-brand-soft text-brand-strong ring-brand/25",
  success: "bg-brand-soft text-brand-strong ring-brand/25",
  warning: "bg-accent-soft text-warning ring-accent/30",
  danger: "bg-danger/10 text-danger ring-danger/25",
  info: "bg-brand-soft text-brand-strong ring-brand/25",
  muted: "bg-canvas text-muted ring-line/70",
};

interface Props extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: Variant;
}

export function Badge({ className, variant = "default", ...props }: Props) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset",
        variants[variant],
        className,
      )}
      {...props}
    />
  );
}

const STATUS_VARIANTS: Record<string, Variant> = {
  confirmed: "success",
  checked_in: "info",
  checked_out: "muted",
  cancelled: "danger",
  no_show: "warning",
  tentative: "warning",
  open: "info",
  closed: "muted",
  posted: "success",
  completed: "success",
  pending: "warning",
  approved: "success",
  processed: "success",
  rejected: "danger",
  held: "warning",
  applied: "success",
  refunded: "muted",
  captured: "success",
  voided: "muted",
  active: "info",
  draft: "muted",
};

/** Statuses that represent something happening right now get a live dot. */
const LIVE_STATUSES = new Set(["checked_in", "open"]);

export function StatusBadge({ status }: { status: string }) {
  return (
    <Badge variant={STATUS_VARIANTS[status] ?? "default"}>
      <span
        aria-hidden="true"
        className={cn(
          "inline-block h-1.5 w-1.5 rounded-full bg-current",
          LIVE_STATUSES.has(status) && "animate-[pulse-dot_2.4s_ease-in-out_infinite] motion-reduce:animate-none",
        )}
      />
      {status.replaceAll("_", " ")}
    </Badge>
  );
}
