import { BrandMark } from "../layout/brand";
import { formatDateTime } from "../../lib/format";

interface PrintMeta {
  label: string;
  value: string;
}

interface Props {
  title: string;
  subtitle?: string;
  meta?: PrintMeta[];
  footer?: React.ReactNode;
  children: React.ReactNode;
}

/**
 * Print-only document layout. Global print styles reveal #print-section and hide
 * the rest of the app. On screen it appears as a clean preview overlay while the
 * browser print dialog is opening.
 */
export function PrintSection({ title, subtitle, meta, footer, children }: Props) {
  return (
    <div
      id="print-section"
      className="fixed inset-0 z-[60] overflow-auto bg-ink/20 p-3 backdrop-blur-[1px] print:static print:inset-auto print:z-auto print:overflow-visible print:bg-white print:p-0 print:backdrop-blur-0"
    >
      <div className="mx-auto w-full max-w-4xl rounded-2xl border border-line bg-white p-5 text-ink shadow-overlay print:max-w-none print:rounded-none print:border-0 print:p-0 print:shadow-none sm:p-8">
        <header className="flex flex-col gap-4 border-b border-line pb-5 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex items-start gap-3">
            <div className="rounded-xl border border-line/70 bg-white p-1.5 shadow-sm print:shadow-none">
              <BrandMark size="md" />
            </div>
            <div className="min-w-0">
              <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-muted">Hospitality Plus</p>
              <h1 className="mt-1 font-display text-2xl font-semibold leading-tight tracking-tight text-ink sm:text-3xl">
                {title}
              </h1>
              {subtitle ? <p className="mt-1.5 text-sm text-muted">{subtitle}</p> : null}
            </div>
          </div>
          <div className="shrink-0 rounded-xl bg-canvas px-3 py-2 text-left text-xs text-muted ring-1 ring-line/70 sm:text-right">
            <p className="font-semibold uppercase tracking-[0.12em] text-[10px] text-muted">Printed on</p>
            <p className="mt-1 font-medium text-ink">{formatDateTime(new Date().toISOString())}</p>
          </div>
        </header>

        {meta && meta.length > 0 ? (
          <dl className="mt-5 grid grid-cols-1 gap-3 rounded-xl border border-line bg-canvas/40 p-4 sm:grid-cols-2 lg:grid-cols-4">
            {meta.map((item) => (
              <div key={item.label} className="min-w-0">
                <dt className="text-[10px] font-semibold uppercase tracking-[0.12em] text-muted">{item.label}</dt>
                <dd className="mt-1 truncate text-sm font-medium text-ink">{item.value}</dd>
              </div>
            ))}
          </dl>
        ) : null}

        <div className="mt-5">{children}</div>

        <footer className="mt-8 flex flex-col gap-2 border-t border-line pt-4 text-[11px] text-muted sm:flex-row sm:items-center sm:justify-between">
          <p className="font-medium text-ink/80">Hospitality Plus</p>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            {footer ?? <span>System generated document</span>}
            <span className="hidden sm:inline" aria-hidden="true">•</span>
            <span>{formatDateTime(new Date().toISOString())}</span>
          </div>
        </footer>
      </div>
    </div>
  );
}
