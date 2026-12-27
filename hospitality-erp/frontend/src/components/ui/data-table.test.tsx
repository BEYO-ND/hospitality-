import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useSessionStore } from "../../store/session";
import { DataTable, toCsv, toExcelHtml } from "./data-table";
import { useToastStore } from "./toast";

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

test("searches and paginates", async () => {
  renderTable({ searchable: true });
  expect(screen.getByLabelText("Go to page")).toHaveValue(1);
  expect(screen.getByText(/showing/i)).toHaveAttribute("aria-live", "polite");
  fireEvent.click(screen.getByRole("button", { name: "Next" }));
  expect(screen.getByLabelText("Go to page")).toHaveValue(2);
  fireEvent.change(screen.getByLabelText("Search"), { target: { value: "RSV-A" } });
  await waitFor(() => expect(screen.getAllByRole("row")).toHaveLength(2));
});

test("ignores surrounding whitespace in search", async () => {
  renderTable({ searchable: true });
  fireEvent.change(screen.getByLabelText("Search"), { target: { value: "  RSV-A  " } });
  await waitFor(() => expect(screen.getAllByRole("row")).toHaveLength(2));
  fireEvent.change(screen.getByLabelText("Search"), { target: { value: "   " } });
  await waitFor(() => expect(screen.getAllByRole("row")).toHaveLength(3));
});

test("shows search progress, then clears the query", async () => {
  renderTable({ searchable: true });
  fireEvent.change(screen.getByLabelText("Search"), { target: { value: "RSV-A" } });
  expect(screen.getByRole("status", { name: /searching/i })).toBeInTheDocument();

  await waitFor(() => expect(screen.getAllByRole("row")).toHaveLength(2));
  expect(screen.queryByRole("status", { name: /searching/i })).not.toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: "Clear search" }));
  expect(screen.getByLabelText("Search")).toHaveValue("");
  await waitFor(() => expect(screen.getAllByRole("row")).toHaveLength(3));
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

test("sorts cards on small screens", () => {
  const original = window.matchMedia;
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches: true,
    media: query,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  })) as unknown as typeof window.matchMedia;
  try {
    renderTable();
    const firstCard = () => screen.getAllByRole("listitem")[0].textContent;
    expect(firstCard()).toContain("RSV-B");

    fireEvent.change(screen.getByLabelText("Sort by"), { target: { value: "code" } });
    expect(firstCard()).toContain("RSV-A");

    fireEvent.click(screen.getByRole("button", { name: "Sort descending" }));
    expect(firstCard()).toContain("RSV-C");
  } finally {
    window.matchMedia = original;
  }
});

test("row actions work on small screens without hijacking nested controls", () => {
  const original = window.matchMedia;
  const onRowClick = vi.fn();
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches: true,
    media: query,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  })) as unknown as typeof window.matchMedia;
  try {
    renderTable({ selectable: true, onRowClick });
    const card = screen.getByRole("button", { name: /RSV-B/ });
    fireEvent.click(screen.getAllByRole("checkbox", { name: /select row/i })[0]);
    expect(onRowClick).not.toHaveBeenCalled();
    fireEvent.click(card);
    fireEvent.keyDown(card, { key: "Enter" });
    expect(onRowClick).toHaveBeenCalledTimes(2);
  } finally {
    window.matchMedia = original;
  }
});

test("long tables scroll with a sticky header and action bar", () => {
  renderTable({ selectable: true, pageSize: 10 });
  const table = screen.getByRole("table");
  expect(table.parentElement).toHaveClass("overflow-auto", "rounded-card", "bg-surface", "shadow-card");
  expect(table.querySelector("thead")).toHaveClass("sticky");

  fireEvent.click(screen.getByRole("checkbox", { name: /select all/i }));
  const actionBar = screen.getByText(/^\d+ selected$/).closest("div");
  expect(actionBar).toHaveClass("sticky");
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
  fireEvent.click(button);
  expect(header).toHaveAttribute("aria-sort", "descending");
  fireEvent.click(button);
  expect(header).toHaveAttribute("aria-sort", "none");
  expect(screen.getAllByRole("row").slice(1)[0]).toHaveTextContent("RSV-B");
});

test("delegates pagination to the server when provided", () => {
  const onPageChange = vi.fn();
  renderTable({ serverPagination: { page: 0, pageSize: 2, total: 10, onPageChange } });
  expect(screen.getByText("10 rows")).toBeInTheDocument();
  expect(screen.getByLabelText("Go to page")).toHaveAttribute("max", "5");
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

test("filters rows with predicate options and restores them", () => {
  localStorage.clear();
  const filters = [
    {
      key: "amount",
      label: "Amount",
      options: [{ value: "high", label: "High", match: (row: Row) => Number(row.amount) >= 20 }],
    },
  ];
  const first = renderTable({ filters, storageKey: "match-table", pageSize: 10 });
  fireEvent.click(screen.getByRole("button", { name: /amount: high/i }));
  expect(screen.getAllByRole("row")).toHaveLength(3);
  first.unmount();

  renderTable({ filters, storageKey: "match-table", pageSize: 10 });
  expect(screen.getByRole("button", { name: /amount: high/i })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getAllByRole("row")).toHaveLength(3);
  localStorage.clear();
});

test("restores the sort order", () => {
  localStorage.clear();
  const first = renderTable({ storageKey: "sort-table" });
  fireEvent.click(screen.getByRole("button", { name: "Code" }));
  expect(screen.getAllByRole("row")[1].textContent).toContain("RSV-A");
  first.unmount();

  renderTable({ storageKey: "sort-table" });
  expect(screen.getAllByRole("row")[1].textContent).toContain("RSV-A");
  localStorage.clear();
});

test("confirms before deleting a saved view", () => {
  localStorage.clear();
  useToastStore.setState({ toasts: [] });
  renderTable({ searchable: true, storageKey: "confirm-views" });
  fireEvent.click(screen.getByText("Views"));
  fireEvent.change(screen.getByLabelText("View name"), { target: { value: "Mine" } });
  fireEvent.click(screen.getByRole("button", { name: "Save view" }));

  fireEvent.click(screen.getByRole("button", { name: "Delete view Mine" }));
  expect(screen.getByText("Delete view Mine?")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(screen.getByRole("button", { name: "Mine" })).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: "Delete view Mine" }));
  fireEvent.click(screen.getByRole("button", { name: "Delete" }));
  expect(screen.queryByRole("button", { name: "Mine" })).not.toBeInTheDocument();

  // The toast offers an undo that restores the view.
  const undo = useToastStore.getState().toasts.at(-1)?.action;
  expect(undo?.label).toBe("Undo");
  act(() => undo?.onClick());
  expect(screen.getByRole("button", { name: "Mine" })).toBeInTheDocument();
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

test("minimal hides the toolbar controls but keeps the rows", () => {
  renderTable({ minimal: true });
  expect(screen.queryByLabelText("Export CSV")).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Print table" })).not.toBeInTheDocument();
  expect(screen.getAllByRole("row")).toHaveLength(3);
});

test("paginate={false} renders every row", () => {
  renderTable({ paginate: false });
  expect(screen.getAllByRole("row")).toHaveLength(4);
  expect(screen.queryByText(/of 2/)).not.toBeInTheDocument();
});

test("persists the page size per user", () => {
  const session = {
    access_token: "a",
    refresh_token: "r",
    token_type: "bearer",
    expires_in: 0,
    tenant_id: "tenant",
    membership_id: "user-a",
  };
  localStorage.clear();
  sessionStorage.clear();
  try {
    useSessionStore.setState({ session });
    const first = renderTable({ storageKey: "sized-table", pageSize: 10 });
    fireEvent.change(screen.getByLabelText("Rows per page"), { target: { value: "25" } });
    first.unmount();

    // Another user on the same browser does not inherit user-a's preference.
    useSessionStore.setState({ session: { ...session, membership_id: "user-b" } });
    const second = renderTable({ storageKey: "sized-table", pageSize: 10 });
    expect(screen.getByLabelText("Rows per page")).toHaveValue("10");
    second.unmount();

    useSessionStore.setState({ session });
    renderTable({ storageKey: "sized-table", pageSize: 10 });
    expect(screen.getByLabelText("Rows per page")).toHaveValue("25");
  } finally {
    useSessionStore.setState({ session: null });
    localStorage.clear();
    sessionStorage.clear();
  }
});

test("exports only the selected rows", () => {
  const createObjectURL = vi.fn(() => "blob:selected");
  Object.assign(URL, { createObjectURL, revokeObjectURL: vi.fn() });
  const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  try {
    renderTable({ selectable: true });
    fireEvent.click(screen.getByRole("checkbox", { name: "Select row 1" }));
    fireEvent.click(screen.getByRole("button", { name: "Export selected" }));
    expect(createObjectURL).toHaveBeenCalledTimes(1);
    expect(click).toHaveBeenCalledTimes(1);
  } finally {
    click.mockRestore();
  }
});

test("shows the visible range and jumps to a page", () => {
  renderTable();
  expect(screen.getByText(/showing 1.2 of 3/i)).toBeInTheDocument();

  const input = screen.getByLabelText("Go to page");
  fireEvent.change(input, { target: { value: "2" } });
  fireEvent.keyDown(input, { key: "Enter" });
  expect(screen.getByText("RSV-C")).toBeInTheDocument();
  expect(screen.getByText(/showing 3.3 of 3/i)).toBeInTheDocument();

  const invalid = screen.getByLabelText("Go to page");
  fireEvent.change(invalid, { target: { value: "99" } });
  fireEvent.blur(invalid);
  expect(screen.getByLabelText("Go to page")).toHaveValue(2);
});

test("CSV export respects the active search and filters", async () => {
  let captured: Blob | null = null;
  Object.assign(URL, {
    createObjectURL: vi.fn((blob: Blob) => {
      captured = blob;
      return "blob:filtered";
    }),
    revokeObjectURL: vi.fn(),
  });
  const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  try {
    renderTable({ searchable: true, pageSize: 10 });
    fireEvent.change(screen.getByLabelText("Search"), { target: { value: "RSV-A" } });
    await waitFor(() => expect(screen.getAllByRole("row")).toHaveLength(2));
    fireEvent.click(screen.getByRole("button", { name: "Export CSV" }));
    const text = await new Promise<string>((resolve) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result));
      reader.readAsText(captured!);
    });
    expect(text.split("\n")[0]).toContain("Code");
    expect(text).toContain("RSV-A");
    expect(text).not.toContain("RSV-B");
  } finally {
    click.mockRestore();
  }
});
