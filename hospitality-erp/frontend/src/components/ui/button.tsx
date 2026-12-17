import { cn } from "../../lib/utils";

type Variant = "default" | "secondary" | "ghost";

interface Props extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
}

const variants: Record<Variant, string> = {
  default: "bg-blue-700 text-white hover:bg-blue-800",
  secondary: "bg-gray-200 text-gray-800 hover:bg-gray-300",
  ghost: "bg-transparent text-blue-700 hover:bg-blue-50",
};

export function Button({ className, variant = "default", ...props }: Props) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center rounded-md px-4 py-2 text-sm font-medium transition-colors disabled:cursor-default disabled:opacity-50",
        variants[variant],
        className,
      )}
      {...props}
    />
  );
}
