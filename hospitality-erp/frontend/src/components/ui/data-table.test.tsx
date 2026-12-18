import { fireEvent, render, screen } from "@testing-library/react";
import { DataTable, toCsv } from "./data-table";

interface Row {
  id: string;
  code: string;
  amount: string;
}

const rows: Row[] = [
  { id: "1", code: "RSV-B", amount: "20.0000" },
  { id: "2", code: "RSV-A", amount: "10.0000" },
  { id: "3", code: "RSV-C", amount: "30.0000" },
];

const columns = [
  { key: "code", header: "Code", sortable: true },
  { key: "amount", header: "Amount" },
];

function renderTable(overrides: Partial<React.ComponentProps<typeof DataTable<Row>>> = {}) {
  return render(<DataTable<Row> columns={columns} rows={rows} rowKey={(row) => row.id} pageSize={2} {...overrides} />);
}

test("sorts by a column in both directions", () => {
  renderTable();
  const codes = () =>
    screen
      .getAllByRole("row")
      .slice(1)
      .map((row) => row.textContent);
  expect(codes()[0]).toContain("RSV-B");
  fireEvent.click(screen.getByRole("button", { name: "Code" }));
  expect(codes()[0]).toContain("RSV-A");
  fireEvent.click(screen.getByRole("button", { name: "Code" }));
  expect(codes()[0]).toContain("RSV-C");
});

test("searches and paginates", () => {
  renderTable({ searchable: true });
  expect(screen.getByText(/1 of 2/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Next" }));
  expect(screen.getByText(/2 of 2/)).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Search"), { target: { value: "RSV-A" } });
  expect(screen.getAllByRole("row")).toHaveLength(2);
});

test("shows the empty state", () => {
  renderTable({ rows: [], emptyTitle: "No rows yet" });
  expect(screen.getByText("No rows yet")).toBeInTheDocument();
});

test("exports CSV with escaping", () => {
  const csv = toCsv(
    [
      { key: "code", header: "Code" },
      { key: "amount", header: "Amount, total" },
    ],
    [{ id: "1", code: 'A "quoted" code', amount: "1.0000" }],
  );
  expect(csv.split("\n")[0]).toBe('Code,"Amount, total"');
  expect(csv.split("\n")[1]).toBe('"A ""quoted"" code",1.0000');
});

test("hides a column through the column picker", () => {
  renderTable();
  expect(screen.getByRole("columnheader", { name: "Amount" })).toBeInTheDocument();
  fireEvent.click(screen.getByText("Columns"));
  fireEvent.click(screen.getByRole("checkbox", { name: "Amount" }));
  expect(screen.queryByRole("columnheader", { name: "Amount" })).not.toBeInTheDocument();
});

test("selects rows and exposes bulk actions", () => {
  const bulk = vi.fn((rows) => <button type="button">Bulk {rows.length}</button>);
  renderTable({ selectable: true, bulkActions: bulk });
  fireEvent.click(screen.getByRole("checkbox", { name: "Select row 1" }));
  expect(screen.getByText("1 selected")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Bulk 1" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("checkbox", { name: /select all/i }));
  expect(screen.getByText("2 selected")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Clear" }));
  expect(screen.queryByText(/selected$/)).not.toBeInTheDocument();
});

test("renders cards instead of a table on small screens", () => {
  const original = window.matchMedia;
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches: true,
    media: query,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  })) as unknown as typeof window.matchMedia;
  try {
    renderTable();
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
    expect(screen.getByText("RSV-B")).toBeInTheDocument();
  } finally {
    window.matchMedia = original;
  }
});

test("restores a saved search filter", () => {
  localStorage.clear();
  const { unmount } = renderTable({ searchable: true, storageKey: "test-table" });
  fireEvent.change(screen.getByLabelText("Search"), { target: { value: "RSV-A" } });
  unmount();
  renderTable({ searchable: true, storageKey: "test-table" });
  expect(screen.getByLabelText("Search")).toHaveValue("RSV-A");
  localStorage.clear();
});

test("filters rows with chips", () => {
  renderTable({
    filters: [
      {
        key: "code",
        label: "Code",
        options: [
          { value: "RSV-A", label: "A" },
          { value: "RSV-B", label: "B" },
        ],
      },
    ],
  });
  fireEvent.click(screen.getByRole("button", { name: /code: a/i }));
  expect(
    screen
      .getAllByRole("row")
      .slice(1)
      .map((row) => row.textContent),
  ).toEqual([expect.stringContaining("RSV-A")]);
  fireEvent.click(screen.getByRole("button", { name: /clear filters/i }));
  expect(screen.getAllByRole("row").slice(1)).toHaveLength(2);
});

test("shows a row-level error", () => {
  renderTable({ rowError: (row) => (row.code === "RSV-A" ? "Unit is blocked" : null) });
  expect(screen.getByRole("alert")).toHaveTextContent("Unit is blocked");
});
