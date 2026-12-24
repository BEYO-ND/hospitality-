import { forwardRef } from "react";
import { cn } from "../../lib/utils";

export const Checkbox = forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(function Checkbox(
  { className, ...props },
  ref,
) {
  return (
    <input
      ref={ref}
      type="checkbox"
      className={cn(
        "h-4 w-4 cursor-pointer rounded border-line accent-brand focus:ring-2 focus:ring-brand/20 disabled:cursor-default disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
});
