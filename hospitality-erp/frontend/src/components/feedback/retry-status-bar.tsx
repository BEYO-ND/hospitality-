import { Loader2 } from "lucide-react";
import { useRetryingQueries } from "../../lib/use-retrying-queries";

/** Slim bar shown while failed queries wait for their automatic retry. */
export function RetryStatusBar() {
  const { retrying, attempt, secondsLeft } = useRetryingQueries();
  if (!retrying) {
    return null;
  }
  return (
    <div
      role="status"
      className="fixed inset-x-0 top-0 z-50 flex animate-fade-in items-center motion-reduce:animate-none justify-center gap-2 bg-accent px-4 py-1.5 text-center text-xs font-medium text-ink"
    >
      <Loader2 size={13} aria-hidden="true" className="animate-spin" />
      Connection issue - retrying in {secondsLeft}s (attempt {attempt})
    </div>
  );
}
