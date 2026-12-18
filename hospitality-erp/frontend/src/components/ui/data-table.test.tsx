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
  return render(
    <DataTable<Row> columns={columns} rows={rows} rowKey={(row) => row.id} pageSize={2} {...overrides} />,
  );
}

test("sorts by a column in both directions", () => {
  renderTable();
  const codes = () => screen.getAllByRole("row").slice(1).map((row) => row.textContent);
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
