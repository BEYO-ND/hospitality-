import { Skeleton, TableSkeleton } from "../ui/skeleton";
import { t } from "../../i18n/messages";

/** Page-shaped loading state: heading, toolbar and a table body. */
export function PageSkeleton() {
  return (
    <div role="status" aria-label={t("ui.loadingPage")} className="grid min-w-0 gap-5">
      <div className="grid min-w-0 gap-2">
        <Skeleton className="h-8 w-56 max-w-full" />
        <Skeleton className="h-4 w-80 max-w-full" />
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Skeleton className="h-9 w-64 max-w-full" />
        <Skeleton className="ml-auto h-9 w-24" />
        <Skeleton className="h-9 w-24" />
      </div>
      <div className="rounded-card border border-line/70 p-3">
        <TableSkeleton rows={6} columns={5} />
      </div>
    </div>
  );
}
