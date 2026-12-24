import { cn } from "../../lib/utils";

interface PageProps {
  children: React.ReactNode;
  className?: string;
}

/** Standard page shell: responsive centered card on the canvas. */
export function Page({ children, className }: PageProps) {
  return (
    <main
      className={cn(
        "mx-auto mt-4 w-full max-w-6xl animate-fade-up rounded-card border border-line/80 bg-surface p-4 text-ink shadow-card motion-reduce:animate-none sm:mt-6 sm:p-6 lg:p-8",
        className,
      )}
    >
      {children}
    </main>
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
