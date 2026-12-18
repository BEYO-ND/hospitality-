import { cn } from "../../lib/utils";

type Variant = "default" | "secondary" | "ghost";

interface Props extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
}

const variants: Record<Variant, string> = {
  default: "bg-brand text-white hover:bg-brand-strong",
  secondary: "border border-line bg-surface text-ink hover:bg-canvas",
  ghost: "bg-transparent text-brand hover:bg-brand-soft",
};

export function Button({ className, variant = "default", ...props }: Props) {
  return (
    <button
      className={cn(
        "inline-flex min-h-11 items-center justify-center rounded-control px-4 py-2 text-sm font-medium transition-colors disabled:cursor-default disabled:opacity-50 sm:min-h-9",
        variants[variant],
        className,
      )}
      {...props}
    />
  );
}
