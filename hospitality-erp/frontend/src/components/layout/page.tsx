import { cn } from "../../lib/utils";

interface PageProps {
  children: React.ReactNode;
  className?: string;
}

/** Standard page content container (Dashboard provides the outer shell). */
export function Page({ children, className }: PageProps) {
  return (
    <div
      className={cn(
        "mx-auto w-full max-w-7xl animate-fade-up text-ink motion-reduce:animate-none",
        className,
      )}
    >
      {children}
    </div>
  );
}

interface PageHeaderProps {
  title: React.ReactNode;
  subtitle?: React.ReactNode;
  actions?: React.ReactNode;
}

export function PageHeader({ title, subtitle, actions }: PageHeaderProps) {
  return (
    <header className="mb-2 flex flex-wrap items-center justify-between gap-4">
      <div className="min-w-0">
        <h1 className="type-title text-ink">{title}</h1>
        {subtitle && <div className="mt-1.5 text-sm text-muted">{subtitle}</div>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  );
}

interface SectionProps {
  title?: React.ReactNode;
  actions?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}

/** Content section with an optional heading and actions. */
export function Section({ title, actions, children, className }: SectionProps) {
  return (
    <section className={cn("grid gap-3", className)}>
      {(title || actions) && (
        <div className="flex flex-wrap items-center justify-between gap-2">
          {title && <h2 className="type-heading text-ink">{title}</h2>}
          {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
        </div>
      )}
      {children}
    </section>
  );
}
