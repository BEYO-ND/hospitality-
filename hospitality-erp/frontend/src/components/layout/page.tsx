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
        "mx-auto w-full max-w-7xl animate-fade-up px-4 text-ink motion-reduce:animate-none sm:px-6 lg:px-8",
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
    <header className="mb-4 flex flex-col gap-3 border-b border-line/70 pb-6 sm:flex-row sm:items-start sm:justify-between">
      <div className="min-w-0">
        <h1 className="type-title text-ink">{title}</h1>
        {subtitle && <div className="mt-1.5 max-w-3xl text-sm leading-6 text-muted">{subtitle}</div>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2 sm:justify-end">{actions}</div>}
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
