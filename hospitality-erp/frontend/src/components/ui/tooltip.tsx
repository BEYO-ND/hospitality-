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
        className="pointer-events-none absolute left-auto right-0 top-full z-30 mt-2 max-w-[calc(100vw-1rem)] translate-x-0 translate-y-1 whitespace-nowrap rounded-control bg-ink px-2.5 py-1.5 text-[11px] font-medium text-surface opacity-0 shadow-lift transition-all duration-150 group-hover:translate-y-0 group-hover:opacity-100 group-focus-within:translate-y-0 group-focus-within:opacity-100 sm:left-1/2 sm:right-auto sm:-translate-x-1/2"
      >
        {label}
      </span>
    </span>
  );
}
