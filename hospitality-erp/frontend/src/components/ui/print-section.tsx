interface Props {
  title: string;
  children: React.ReactNode;
}

/**
 * Only visible in the printed output: the global print styles show
 * `#print-section` and hide everything else.
 */
export function PrintSection({ title, children }: Props) {
  return (
    <div id="print-section" className="bg-surface p-4 text-ink">
      <h1 className="mb-3 text-xl font-semibold">{title}</h1>
      {children}
    </div>
  );
}
