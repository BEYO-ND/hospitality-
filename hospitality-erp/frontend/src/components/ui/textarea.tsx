import { forwardRef } from "react";
import { cn } from "../../lib/utils";

export const Textarea = forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(
  ({ className, ...props }, ref) => (
    <textarea
      ref={ref}
      className={cn(
        "min-h-11 w-full rounded-control border border-line bg-surface px-3 py-2 text-sm text-ink shadow-[inset_0_1px_2px_rgba(17,17,17,0.04)] outline-none transition-all duration-200",
        "placeholder:text-muted/80 hover:border-muted/40 focus:border-brand focus:ring-4 focus:ring-brand/15",
        "aria-[invalid=true]:border-danger/70 aria-[invalid=true]:focus:border-danger aria-[invalid=true]:focus:ring-danger/15",
        className,
      )}
      {...props}
    />
  ),
);
Textarea.displayName = "Textarea";
