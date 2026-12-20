import { forwardRef } from "react";
import { cn } from "../../lib/utils";

export const Input = forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => (
    <input
      ref={ref}
      className={cn(
        "min-h-11 w-full rounded-control border border-line bg-surface px-3 py-2 text-sm text-ink shadow-[inset_0_1px_2px_rgba(24,37,33,0.04)] outline-none transition-all duration-200",
        "placeholder:text-muted/80 hover:border-muted/40 focus:border-brand focus:ring-4 focus:ring-brand/15 sm:min-h-0",
        className,
      )}
      {...props}
    />
  ),
);
Input.displayName = "Input";
