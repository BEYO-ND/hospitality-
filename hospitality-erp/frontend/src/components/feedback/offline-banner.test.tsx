import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, render, screen } from "@testing-library/react";
import { OfflineBanner } from "./offline-banner";

function renderBanner() {
  const client = new QueryClient();
  return render(
    <QueryClientProvider client={client}>
      <OfflineBanner />
    </QueryClientProvider>,
  );
}

test("shows and hides with connectivity events", () => {
  renderBanner();
  expect(screen.queryByRole("status")).not.toBeInTheDocument();

  act(() => {
    window.dispatchEvent(new Event("offline"));
  });
  expect(screen.getByRole("status")).toHaveTextContent(/offline/i);

  act(() => {
    window.dispatchEvent(new Event("online"));
  });
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
});
