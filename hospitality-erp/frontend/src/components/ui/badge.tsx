import { cn } from "../../lib/utils";

type Variant = "default" | "success" | "warning" | "danger" | "info" | "muted";

const variants: Record<Variant, string> = {
  default: "bg-brand-soft text-brand-strong ring-brand/20",
  success: "bg-success/10 text-success ring-success/20",
  warning: "bg-warning/10 text-warning ring-warning/20",
  danger: "bg-danger/10 text-danger ring-danger/20",
  info: "bg-info/10 text-info ring-info/20",
  muted: "bg-canvas text-muted ring-line/60",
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
