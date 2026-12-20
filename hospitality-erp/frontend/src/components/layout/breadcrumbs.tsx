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
          <button type="button" className="hover:text-ink" onClick={onHome}>
            Dashboard
          </button>
        </li>
        {group && (
          <>
            <li aria-hidden="true">/</li>
            <li>{group}</li>
          </>
        )}
        <li aria-hidden="true">/</li>
        <li aria-current="page" className="font-medium text-ink">
          {label}
        </li>
      </ol>
    </nav>
  );
}
