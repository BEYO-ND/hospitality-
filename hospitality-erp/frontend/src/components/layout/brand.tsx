import logoUrl from "../../../assests/logo-warm.png";
import brandUrl from "../../../assests/brand-warm.png";
import { cn } from "../../lib/utils";

interface BrandMarkProps {
  size?: "sm" | "md" | "lg";
  className?: string;
}

const markSizes = {
  sm: "h-8 w-8",
  md: "h-10 w-10",
  lg: "h-12 w-12",
};

export function BrandMark({ size = "md", className }: BrandMarkProps) {
  return (
    <img
      src={logoUrl}
      alt="Hospitality Plus"
      className={cn(markSizes[size], "shrink-0 rounded-xl object-contain", className)}
    />
  );
}

interface BrandWordmarkProps {
  className?: string;
}

export function BrandWordmark({ className }: BrandWordmarkProps) {
  return (
    <img
      src={brandUrl}
      alt="Hospitality Plus"
      className={cn("h-auto max-h-20 w-full max-w-[280px] object-contain object-left", className)}
    />
  );
}
