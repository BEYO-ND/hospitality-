import { t } from "../../i18n/messages";

interface Props {
  group?: string;
  label: string;
  onHome: () => void;
}

export function Breadcrumbs({ group, label, onHome }: Props) {
  return (
    <nav aria-label="Breadcrumb" className="min-w-0 truncate text-xs text-muted">
      <ol className="flex flex-wrap items-center gap-1">
        <li>
          <button
            type="button"
            className="inline-flex min-h-11 items-center hover:text-ink lg:min-h-0"
            onClick={onHome}
          >
            {t("shell.dashboard")}
          </button>
        </li>
        {group && (
          <>
            <li aria-hidden="true">/</li>
            <li className="max-w-[14rem] truncate" title={group}>
              {group}
            </li>
          </>
        )}
        <li aria-hidden="true">/</li>
        <li aria-current="page" className="max-w-[16rem] truncate font-medium text-ink" title={label}>
          {label}
        </li>
      </ol>
    </nav>
  );
}
