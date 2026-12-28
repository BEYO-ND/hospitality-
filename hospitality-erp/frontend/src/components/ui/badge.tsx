import { cn } from "../../lib/utils";

type Variant = "default" | "success" | "warning" | "danger" | "info" | "muted";

/* Distinct semantic tones using the orange/yellow/black/white identity palette. */
const variants: Record<Variant, string> = {
  default: "bg-surface text-ink ring-ink/20",
  success: "bg-brand-soft text-brand-strong ring-brand/30",
  warning: "bg-accent-soft text-warning ring-accent/40",
  danger: "bg-danger/10 text-danger ring-danger/25",
  info: "bg-deep text-paper ring-deep dark:ring-white/20",
  muted: "bg-canvas text-muted ring-line",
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
  received: "info",
  under_review: "warning",
  awaiting_deposit: "warning",
  awaiting_guest_acceptance: "warning",
  additional_information_required: "warning",
  alternative_proposed: "warning",
  declined: "danger",
  expired: "muted",
  payment_pending: "warning",
  paid: "success",
  partially_paid: "warning",
  not_required: "muted",
  failed: "danger",
  refunded_payment: "muted",
  disabled: "muted",
  inactive: "muted",
  removed: "muted",
  queued: "info",
  issued: "success",
  assigned: "info",
  in_progress: "info",
  preparing: "info",
  served: "success",
  ready: "success",
  clean: "success",
  inspected: "success",
  dirty: "warning",
  out_of_order: "danger",
  maintenance: "warning",
  suspended: "warning",
  dead_letter: "danger",
  void: "muted",
  overdue: "danger",
  past_due: "danger",
  unpaid: "warning",
  resolved: "success",
  trial: "muted",
  cleaning: "info",
  dispatched: "info",
  submitted: "info",
  sent: "info",
  delivered: "success",
  bounced: "danger",
  ordered: "info",
  partial: "warning",
  partially_received: "warning",
  locked: "muted",
  processing: "info",
  on_hold: "warning",
  skipped: "muted",
};

/** Statuses that represent something happening right now get a live dot. */
const LIVE_STATUSES = new Set(["checked_in", "open", "received", "under_review", "awaiting_deposit"]);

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
      <span className="first-letter:uppercase">{status.replaceAll("_", " ")}</span>
    </Badge>
  );
}
