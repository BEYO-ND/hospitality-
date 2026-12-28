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
      className="pointer-events-auto flex w-full animate-fade-in items-center motion-reduce:animate-none justify-center gap-2 bg-accent px-4 py-2 text-center text-xs font-semibold text-deep shadow-sm"
    >
      <Loader2 size={13} aria-hidden="true" className="animate-spin" />
      Connection issue - retrying in {secondsLeft}s (attempt {attempt})
    </div>
  );
}
