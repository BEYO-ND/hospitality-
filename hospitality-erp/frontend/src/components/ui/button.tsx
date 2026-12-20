import { cn } from "../../lib/utils";

type Variant = "default" | "secondary" | "ghost" | "accent";

interface Props extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
}

const variants: Record<Variant, string> = {
  default: "bg-brand text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.18)] hover:bg-brand-strong hover:shadow-glow",
  secondary: "border border-line bg-surface text-ink hover:border-brand/40 hover:bg-brand-soft/40",
  ghost: "bg-transparent text-brand hover:bg-brand-soft/60",
  accent: "bg-accent text-ink shadow-[inset_0_1px_0_rgba(255,255,255,0.35)] hover:brightness-105 hover:shadow-gold",
};

export function Button({ className, variant = "default", ...props }: Props) {
  return (
    <button
      className={cn(
        "group/btn relative inline-flex min-h-11 items-center justify-center gap-2 overflow-hidden rounded-control px-4 py-2 text-sm font-semibold tracking-[-0.01em]",
        "transition-all duration-200 ease-out active:scale-[0.985] disabled:pointer-events-none disabled:opacity-50 sm:min-h-9",
        // Light sweep on hover for the filled variants.
        (variant === "default" || variant === "accent") &&
          "before:absolute before:inset-0 before:-translate-x-full before:bg-gradient-to-r before:from-transparent before:via-white/25 before:to-transparent before:transition-transform before:duration-700 before:ease-out hover:before:translate-x-full",
        variants[variant],
        className,
      )}
      {...props}
    />
  );
}
