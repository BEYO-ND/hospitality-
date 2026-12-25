import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { expectNoA11yViolations } from "../test/axe";
import { markTicketLinePrepared } from "../api";
import { Kitchen } from "./Kitchen";

vi.mock("../api", () => ({
  requestIdOf: vi.fn(() => undefined),
  listKitchenTickets: vi.fn().mockResolvedValue([
    {
      id: "ticket-1",
      order_number: "ORD-1",
      station: "hot",
      status: "in_progress",
      created_at: "2026-12-22T10:00:00Z",
      age_seconds: 125,
      lines: [
        { id: "line-1", description: "Soup", quantity: "2.0000", prepared_quantity: "0.0000", status: "pending" },
        { id: "line-2", description: "Bread", quantity: "1.0000", prepared_quantity: "1.0000", status: "ready" },
      ],
    },
  ]),
  markTicketLinePrepared: vi.fn().mockResolvedValue({ id: "line-1", prepared_quantity: "2.0000", status: "ready" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("lists tickets and marks a line ready", async () => {
  renderWithQuery(<Kitchen token="t" />);
  expect(await screen.findByText("#ORD-1")).toBeInTheDocument();
  expect(screen.getByText("2:05")).toBeInTheDocument();
  expect(screen.getByText("Done")).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: "Ready" }));
  await waitFor(() => expect(vi.mocked(markTicketLinePrepared)).toHaveBeenCalledWith("t", "line-1", "2.0000"));
});

test("links to the restaurant order form to create a kitchen ticket", async () => {
  window.location.hash = "";
  renderWithQuery(<Kitchen token="t" />);
  await screen.findByText("#ORD-1");
  fireEvent.click(screen.getByRole("button", { name: "New order" }));
  expect(window.location.hash).toBe("#restaurant");
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Kitchen token="t" />);
  await screen.findByText("#ORD-1");
  await expectNoA11yViolations(container);
});
