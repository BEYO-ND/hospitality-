interface TooltipProps {
  label: string;
  children: React.ReactNode;
}

/** Lightweight accessible tooltip shown on hover and keyboard focus. */
export function Tooltip({ label, children }: TooltipProps) {
  return (
    <span className="group relative inline-flex">
      {children}
      <span
        role="tooltip"
        className="pointer-events-none absolute left-1/2 top-full z-30 mt-2 -translate-x-1/2 whitespace-nowrap rounded-control bg-ink px-2 py-1 text-xs text-surface opacity-0 shadow-card transition-opacity group-hover:opacity-100 group-focus-within:opacity-100"
      >
        {label}
      </span>
    </span>
  );
}
