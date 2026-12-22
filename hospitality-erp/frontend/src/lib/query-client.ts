import { MutationCache, QueryClient } from "@tanstack/react-query";
import { toast } from "../components/ui/toast";
import { errorMessage } from "./error-copy";

/**
 * One client for the app. Every failed mutation surfaces as a toast unless the
 * caller already handles the error itself, so no failure is silently swallowed.
 */
export function createQueryClient(): QueryClient {
  return new QueryClient({
    mutationCache: new MutationCache({
      onError: (error, _variables, _context, mutation) => {
        if (!mutation.options.onError) {
          toast(errorMessage(error), "error");
        }
      },
    }),
    defaultOptions: {
      queries: { retry: 2, retryDelay: (attempt) => Math.min(1000 * 2 ** attempt, 8000), staleTime: 30_000 },
    },
  });
}
