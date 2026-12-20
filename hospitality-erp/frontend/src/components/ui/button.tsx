import { cn } from "../../lib/utils";

type Variant = "default" | "secondary" | "ghost" | "accent" | "danger";

interface Props extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
}

/*
 * Green = primary, orange = secondary emphasis, red = destructive.
 * Filled green uses the deep shade (#087443) so white text keeps AA contrast;
 * #16A36A stays the identity color for accents, rings and indicators.
 */
const variants: Record<Variant, string> = {
  default:
    "bg-brand-strong text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.16)] hover:brightness-90 hover:shadow-glow dark:bg-brand dark:text-deep dark:hover:brightness-105",
  accent:
    "bg-accent text-ink shadow-[inset_0_1px_0_rgba(255,255,255,0.35)] hover:bg-accent-strong hover:shadow-gold dark:text-deep",
  danger: "bg-danger text-white hover:brightness-110 dark:text-canvas",
  secondary:
    "border border-line bg-surface text-ink hover:border-brand/40 hover:bg-brand-soft/50 hover:text-brand-strong",
  ghost: "bg-transparent text-brand-strong hover:bg-brand-soft/60 dark:text-brand",
};

export function Button({ className, variant = "default", ...props }: Props) {
  return (
    <button
      className={cn(
        "group/btn relative inline-flex min-h-11 items-center justify-center gap-2 overflow-hidden rounded-full px-5 py-2 text-[13px] font-semibold tracking-[0.01em]",
        "transition-all duration-200 ease-out active:scale-[0.985] disabled:pointer-events-none disabled:opacity-50 sm:min-h-9",
        // Light sweep on hover for the filled variants.
        (variant === "default" || variant === "accent" || variant === "danger") &&
          "before:absolute before:inset-0 before:-translate-x-full before:bg-gradient-to-r before:from-transparent before:via-white/25 before:to-transparent before:transition-transform before:duration-700 before:ease-out hover:before:translate-x-full",
        variants[variant],
        className,
      )}
      {...props}
    />
  );
}
