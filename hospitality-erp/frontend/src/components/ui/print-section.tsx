import { useEffect } from "react";
import { Building2, CalendarClock, FileText, Hash, X } from "lucide-react";
import { BrandMark } from "../layout/brand";
import { formatDateTime } from "../../lib/format";
import { t } from "../../i18n/messages";

interface PrintMeta {
  label: string;
  value: string;
}

interface Props {
  title: string;
  subtitle?: string;
  /** Document/reference number shown in the letterhead and footer. */
  documentNumber?: string;
  /** Property / hotel / resort name shown in the letterhead. */
  propertyName?: string;
  /** Extra property detail line (address, phone, etc.). */
  propertyDetail?: string;
  meta?: PrintMeta[];
  footer?: React.ReactNode;
  onClose?: () => void;
  children: React.ReactNode;
}

/**
 * Print-only document layout. Global print styles reveal #print-section and hide
 * the rest of the app. On screen it appears as a clean preview overlay while the
 * browser print dialog is opening.
 */
export function PrintSection({
  title,
  subtitle,
  documentNumber,
  propertyName,
  propertyDetail,
  meta,
  footer,
  onClose,
  children,
}: Props) {
  const printedAt = formatDateTime(new Date().toISOString());

  useEffect(() => {
    if (!onClose) {
      return;
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose?.();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  return (
    <div
      id="print-section"
      role={onClose ? "dialog" : undefined}
      aria-modal={onClose ? true : undefined}
      aria-label={onClose ? title : undefined}
      className="fixed inset-0 z-[60] overflow-auto bg-deep/40 p-3 backdrop-blur-sm print:static print:inset-auto print:z-auto print:overflow-visible print:bg-white print:p-0 print:backdrop-blur-0 [--color-ink:17_17_17] [--color-muted:82_82_82] [--color-line:229_229_229] [--color-canvas:250_250_250] [--color-brand-strong:194_65_12] [--color-brand-soft:255_237_213]"
    >
      <div className="relative mx-auto w-full max-w-4xl rounded-card border border-line bg-white p-5 text-ink shadow-overlay print:max-w-none print:rounded-none print:border-0 print:p-0 print:shadow-none sm:p-8">
        {onClose && (
          <button
            type="button"
            aria-label={t("ui.closeDialog")}
            onClick={onClose}
            className="no-print absolute right-3 top-3 inline-flex h-11 w-11 items-center justify-center rounded-full border border-line bg-surface text-muted shadow-sm transition-colors hover:bg-canvas hover:text-ink"
          >
            <X size={16} aria-hidden="true" />
          </button>
        )}
        {/* Letterhead */}
        <header className="border-b-2 border-brand/20 pb-5 print:pb-4">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div className="flex items-start gap-3">
              <div className="rounded-xl border border-line/70 bg-white p-1.5 shadow-sm print:shadow-none">
                <BrandMark size="md" />
              </div>
              <div className="min-w-0">
                <p className="text-[10px] font-semibold uppercase tracking-[0.24em] text-brand-strong">
                  Hospitality Plus
                </p>
                <h1 className="mt-1 font-display text-2xl font-semibold leading-tight tracking-tight text-ink sm:text-3xl">
                  {title}
                </h1>
                {subtitle ? <p className="mt-1 text-sm text-muted">{subtitle}</p> : null}
                {(propertyName || propertyDetail) && (
                  <div className="mt-2 flex items-start gap-1.5 text-xs text-muted">
                    <Building2 size={13} className="mt-0.5 shrink-0 text-brand-strong" aria-hidden="true" />
                    <span className="min-w-0">
                      {propertyName && <span className="font-medium text-ink/80">{propertyName}</span>}
                      {propertyName && propertyDetail ? <span className="text-muted"> · </span> : null}
                      {propertyDetail ? <span>{propertyDetail}</span> : null}
                    </span>
                  </div>
                )}
              </div>
            </div>

            <div className="grid gap-2 text-left sm:text-right">
              {documentNumber && (
                <div className="inline-flex items-center gap-2 self-start rounded-lg border border-brand/20 bg-brand-soft/40 px-3 py-2 sm:self-end">
                  <Hash size={14} className="text-brand-strong" aria-hidden="true" />
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-[0.12em] text-muted">Document No.</p>
                    <p className="font-mono text-sm font-semibold text-ink">{documentNumber}</p>
                  </div>
                </div>
              )}
              <div className="inline-flex items-center gap-2 self-start rounded-lg bg-canvas px-3 py-2 text-xs text-muted ring-1 ring-line/70 sm:self-end">
                <CalendarClock size={14} className="text-muted" aria-hidden="true" />
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-[0.12em] text-muted">Printed on</p>
                  <p className="mt-0.5 font-medium text-ink">{printedAt}</p>
                </div>
              </div>
            </div>
          </div>

          <div className="mt-4 flex items-center gap-2 text-[10px] font-medium uppercase tracking-[0.16em] text-muted">
            <span className="h-px flex-1 bg-line" aria-hidden="true" />
            <span className="inline-flex items-center gap-1.5">
              <FileText size={11} aria-hidden="true" className="text-brand-strong" />
              Official document
            </span>
            <span className="h-px flex-1 bg-line" aria-hidden="true" />
          </div>
        </header>

        {meta && meta.length > 0 ? (
          <dl className="mt-5 grid grid-cols-1 gap-3 rounded-xl border border-line bg-canvas/40 p-4 sm:grid-cols-2 lg:grid-cols-4 print:grid-cols-4">
            {meta.map((item, index) => (
              <div key={item.label} className="min-w-0">
                <dt className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.12em] text-muted">
                  <span className="grid h-4 w-4 place-items-center rounded-full bg-brand-soft text-[9px] font-bold text-brand-strong" aria-hidden="true">
                    {index + 1}
                  </span>
                  {item.label}
                </dt>
                <dd className="mt-1 truncate pl-5 text-sm font-medium text-ink">{item.value}</dd>
              </div>
            ))}
          </dl>
        ) : null}

        <div className="mt-5">{children}</div>

        <footer className="mt-8 border-t-2 border-brand/20 pt-4 text-[11px] text-muted print:break-inside-avoid">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
            <div className="space-y-1">
              <p className="font-semibold text-ink/85">{propertyName ?? "Hospitality Plus"}</p>
              <p>{propertyDetail ?? "Hotel / Resort management system"}</p>
              {footer ? <div className="pt-1 text-muted">{footer}</div> : <p className="text-muted">System generated document</p>}
            </div>
            <div className="space-y-1 sm:text-right">
              <div className="inline-flex items-center gap-2 sm:justify-end">
                <span className="grid h-7 w-7 place-items-center rounded-lg bg-ink text-[10px] font-bold tracking-tight text-white" aria-hidden="true">
                  B
                </span>
                <span>
                  <span className="block text-[10px] uppercase tracking-[0.14em] text-muted">Powered by</span>
                  <span className="font-semibold text-ink">Beyond Software</span>
                </span>
              </div>
              <p>
                {documentNumber ? <span className="font-mono">Ref: {documentNumber}</span> : null}
                {documentNumber ? <span className="mx-1.5 text-line" aria-hidden="true">|</span> : null}
                <span>{printedAt}</span>
              </p>
            </div>
          </div>
        </footer>
      </div>
    </div>
  );
}
