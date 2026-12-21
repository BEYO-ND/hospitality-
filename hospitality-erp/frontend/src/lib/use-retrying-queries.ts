import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

export interface RetryState {
  retrying: boolean;
  /** Highest retry attempt across failing queries. */
  attempt: number;
  /** Seconds until the next automatic retry. */
  secondsLeft: number;
}

/** Mirrors the retryDelay configured on the QueryClient in main.tsx. */
export function retryDelayMs(failureCount: number): number {
  return Math.min(1000 * 2 ** failureCount, 8000);
}

/** Tracks queries that failed and are waiting for their automatic retry. */
export function useRetryingQueries(): RetryState {
  const queryClient = useQueryClient();
  const [state, setState] = useState<RetryState>({ retrying: false, attempt: 0, secondsLeft: 0 });

  useEffect(() => {
    const cache = queryClient.getQueryCache();
    function update() {
      const retrying = cache
        .getAll()
        .filter((query) => query.state.fetchFailureCount > 0 && query.state.fetchStatus === "fetching");
      if (retrying.length === 0) {
        setState((current) => (current.retrying ? { retrying: false, attempt: 0, secondsLeft: 0 } : current));
        return;
      }
      const attempt = Math.max(...retrying.map((query) => query.state.fetchFailureCount));
      const nextAt = Math.min(
        ...retrying.map((query) => query.state.errorUpdatedAt + retryDelayMs(query.state.fetchFailureCount)),
      );
      setState({ retrying: true, attempt, secondsLeft: Math.max(0, Math.ceil((nextAt - Date.now()) / 1000)) });
    }
    update();
    const unsubscribe = cache.subscribe(update);
    return unsubscribe;
  }, [queryClient]);

  // Tick the countdown only while something is actually retrying.
  useEffect(() => {
    if (!state.retrying) {
      return;
    }
    const interval = setInterval(() => {
      setState((current) => ({ ...current, secondsLeft: Math.max(0, current.secondsLeft - 1) }));
    }, 1000);
    return () => clearInterval(interval);
  }, [state.retrying]);

  return state;
}
