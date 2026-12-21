import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { postFolioPayment } from "../api";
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

test("optimistically updates the balance while a payment is pending", async () => {
  vi.mocked(postFolioPayment).mockReturnValue(new Promise(() => {}));
  renderWithQuery(<FolioDetailPage token="t" />);
  fireEvent.change(screen.getByLabelText(/folio id/i), { target: { value: "f1" } });
  fireEvent.click(screen.getByRole("button", { name: /load/i }));
  await screen.findAllByText(/FOL-1/);
  fireEvent.change(screen.getByLabelText(/amount/i), { target: { value: "40" } });
  fireEvent.click(screen.getByRole("button", { name: /^pay$/i }));
  expect(await screen.findByText(/pending/)).toBeInTheDocument();
  expect(screen.getAllByText(/60\.00/).length).toBeGreaterThan(0);
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<FolioDetailPage token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
