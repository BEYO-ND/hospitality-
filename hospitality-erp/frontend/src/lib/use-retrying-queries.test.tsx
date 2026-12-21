import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { retryDelayMs, useRetryingQueries } from "./use-retrying-queries";

function Harness() {
  const state = useRetryingQueries();
  return <span data-testid="state">{state.retrying ? `retrying-${state.attempt}` : "idle"}</span>;
}

test("reports a query that is waiting for its automatic retry", async () => {
  const client = new QueryClient({ defaultOptions: { queries: { retry: 2, retryDelay: 800 } } });
  render(
    <QueryClientProvider client={client}>
      <Harness />
    </QueryClientProvider>,
  );
  void client.fetchQuery({ queryKey: ["boom"], queryFn: () => Promise.reject(new Error("boom")) }).catch(() => {});
  expect(await screen.findByText(/retrying/)).toBeInTheDocument();
  await waitFor(() => expect(screen.getByTestId("state")).toHaveTextContent("idle"), { timeout: 8000 });
});

test("retry delay is capped", () => {
  expect(retryDelayMs(0)).toBe(1000);
  expect(retryDelayMs(2)).toBe(4000);
  expect(retryDelayMs(10)).toBe(8000);
});
