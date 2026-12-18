import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { FolioDetailPage } from "./FolioDetail";

vi.mock("../api", () => ({
  getFolio: vi.fn().mockResolvedValue({
    folio: { id: "f1", code: "FOL-1", status: "open" },
    balance: "100.0000",
    lines: [{ id: "l1", line_type: "room_charge", amount: "100.0000", status: "active" }],
    payments: [],
  }),
  postFolioPayment: vi.fn(),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("loads a folio and prints it", async () => {
  const print = vi.fn();
  vi.stubGlobal("print", print);
  try {
    renderWithQuery(<FolioDetailPage token="t" />);
    fireEvent.change(screen.getByLabelText(/folio id/i), { target: { value: "f1" } });
    fireEvent.click(screen.getByRole("button", { name: /load/i }));
    expect((await screen.findAllByText(/FOL-1/)).length).toBeGreaterThan(0);
    expect(screen.getByText(/room_charge/)).toBeInTheDocument();
    expect(screen.getByText(/Balance:/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /print/i }));
    expect(print).toHaveBeenCalledTimes(1);
  } finally {
    vi.unstubAllGlobals();
  }
});
