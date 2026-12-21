import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { DataTable, toCsv, toExcelHtml } from "./data-table";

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

test("exposes sortable headers as keyboard buttons with aria-sort", () => {
  renderTable();
  const header = screen.getByRole("columnheader", { name: /code/i });
  expect(header).toHaveAttribute("aria-sort", "none");
  const button = screen.getByRole("button", { name: "Code" });
  button.focus();
  expect(button).toHaveFocus();
  fireEvent.click(button);
  expect(header).toHaveAttribute("aria-sort", "ascending");
});

test("delegates pagination to the server when provided", () => {
  const onPageChange = vi.fn();
  renderTable({ serverPagination: { page: 0, pageSize: 2, total: 10, onPageChange } });
  expect(screen.getByText("10 rows")).toBeInTheDocument();
  expect(screen.getByText(/1 of 5/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Next" }));
  expect(onPageChange).toHaveBeenCalledWith(1);
});

test("reorders columns through the column menu", () => {
  renderTable();
  const headers = () => screen.getAllByRole("columnheader").map((header) => header.textContent?.trim());
  expect(headers()[0]).toContain("Code");
  fireEvent.click(screen.getByText("Columns"));
  fireEvent.click(screen.getByRole("button", { name: "Move Amount left" }));
  expect(headers()[0]).toContain("Amount");
});

test("toggles row density", () => {
  renderTable();
  fireEvent.click(screen.getByRole("button", { name: "Compact rows" }));
  expect(screen.getByRole("button", { name: "Comfortable rows" })).toBeInTheDocument();
});

test("sticks the first column when requested", () => {
  renderTable({ stickyFirstColumn: true });
  const firstHeader = screen.getAllByRole("columnheader")[0];
  expect(firstHeader.className).toContain("sticky");
});

test("saves and reapplies a named view", () => {
  localStorage.clear();
  renderTable({ searchable: true, storageKey: "views-table" });
  fireEvent.change(screen.getByLabelText("Search"), { target: { value: "RSV-A" } });
  fireEvent.click(screen.getByText("Views"));
  fireEvent.change(screen.getByLabelText("View name"), { target: { value: "Only A" } });
  fireEvent.click(screen.getByRole("button", { name: "Save view" }));
  fireEvent.change(screen.getByLabelText("Search"), { target: { value: "" } });
  fireEvent.click(screen.getByRole("button", { name: "Only A" }));
  expect(screen.getByLabelText("Search")).toHaveValue("RSV-A");
  localStorage.clear();
});

test("groups rows by a column and collapses a group", () => {
  render(
    <DataTable<Row>
      columns={columns}
      rows={[
        { id: "1", code: "A", amount: "10" },
        { id: "2", code: "A", amount: "20" },
        { id: "3", code: "B", amount: "30" },
      ]}
      rowKey={(row) => row.id}
      groupBy="code"
      pageSize={10}
    />,
  );
  const groupA = screen.getByRole("button", { name: /^A/ });
  expect(groupA).toHaveAttribute("aria-expanded", "true");
  fireEvent.click(groupA);
  expect(screen.getByRole("button", { name: /^A/ })).toHaveAttribute("aria-expanded", "false");
});

test("expands a row preview", () => {
  renderTable({ renderExpanded: (row) => <p>Preview {row.code}</p> });
  fireEvent.click(screen.getAllByRole("button", { name: "Expand row" })[0]);
  expect(screen.getByText(/preview rsv-b/i)).toBeInTheDocument();
});

test("opens the active row with the keyboard", () => {
  const onRowClick = vi.fn();
  renderTable({ onRowClick });
  fireEvent.keyDown(window, { key: "j" });
  fireEvent.keyDown(window, { key: "Enter" });
  expect(onRowClick).toHaveBeenCalledWith(expect.objectContaining({ id: "1" }));
});

test("edits a cell in place", async () => {
  const onCellEdit = vi.fn().mockResolvedValue(undefined);
  renderTable({ editableColumns: ["code"], onCellEdit });
  fireEvent.doubleClick(screen.getByRole("cell", { name: "RSV-B" }));
  const input = screen.getByRole("textbox", { name: "Edit Code" });
  fireEvent.change(input, { target: { value: "RSV-Z" } });
  fireEvent.keyDown(input, { key: "Enter" });
  await waitFor(() =>
    expect(onCellEdit).toHaveBeenCalledWith(expect.anything(), expect.objectContaining({ key: "code" }), "RSV-Z"),
  );
});

test("renders a muted dash for empty values", () => {
  render(<DataTable<Row> columns={columns} rows={[{ id: "1", code: "", amount: "10" }]} rowKey={(row) => row.id} />);
  expect(screen.getByText("—")).toHaveClass("text-muted/60");
});

test("builds an Excel-compatible export", () => {
  const html = toExcelHtml([{ key: "code", header: "Code" }], [{ id: "1", code: "A & <B>" }]);
  expect(html).toContain("<th>Code</th>");
  expect(html).toContain("A &amp; &lt;B&gt;");
});

test("prints the full table", async () => {
  const print = vi.spyOn(window, "print").mockImplementation(() => {});
  try {
    renderTable({ caption: "Reservations" });
    fireEvent.click(screen.getByRole("button", { name: "Print table" }));
    await waitFor(() => expect(print).toHaveBeenCalled());
    expect(document.getElementById("print-section")).toHaveTextContent("Reservations");
  } finally {
    print.mockRestore();
  }
});
