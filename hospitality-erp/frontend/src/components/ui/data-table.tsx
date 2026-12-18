import { ArrowDown, ArrowUp, Download } from "lucide-react";
import { useMemo, useState } from "react";
import { cn } from "../../lib/utils";
import { Button } from "./button";
import { EmptyState } from "../feedback/empty-state";
import { Input } from "./input";
import { TableSkeleton } from "./skeleton";

export interface Column<T> {
  key: string;
  header: string;
  sortable?: boolean;
  render?: (row: T) => React.ReactNode;
  csv?: (row: T) => string;
}

interface Props<T> {
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string;
  loading?: boolean;
  searchable?: boolean;
  searchText?: (row: T) => string;
  pageSize?: number;
  emptyTitle?: string;
  emptyDescription?: string;
  onRowClick?: (row: T) => void;
}

function rawValue<T>(row: T, column: Column<T>): unknown {
  return (row as Record<string, unknown>)[column.key];
}

function csvCell(value: string): string {
  return /[",\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value;
}

export function toCsv<T>(columns: Column<T>[], rows: T[]): string {
  const header = columns.map((column) => csvCell(column.header)).join(",");
  const lines = rows.map((row) =>
    columns
      .map((column) => csvCell(String(column.csv ? column.csv(row) : (rawValue(row, column) ?? ""))))
      .join(","),
  );
  return [header, ...lines].join("\n");
}

export function DataTable<T>({
  columns,
  rows,
  rowKey,
  loading = false,
  searchable = false,
  searchText,
  pageSize = 10,
  emptyTitle = "Nothing here yet",
  emptyDescription,
  onRowClick,
}: Props<T>) {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<{ key: string; direction: "asc" | "desc" } | null>(null);
  const [page, setPage] = useState(0);

  const filtered = useMemo(() => {
    if (!query) {
      return rows;
    }
    const needle = query.toLowerCase();
    return rows.filter((row) => {
      const haystack = searchText
        ? searchText(row)
        : columns.map((column) => String(rawValue(row, column) ?? "")).join(" ");
      return haystack.toLowerCase().includes(needle);
    });
  }, [rows, query, searchText, columns]);

  const sorted = useMemo(() => {
    if (!sort) {
      return filtered;
    }
    const column = columns.find((item) => item.key === sort.key);
    if (!column) {
      return filtered;
    }
    return [...filtered].sort((a, b) => {
      const left = String(rawValue(a, column) ?? "");
      const right = String(rawValue(b, column) ?? "");
      const result = left.localeCompare(right, undefined, { numeric: true });
      return sort.direction === "asc" ? result : -result;
    });
  }, [filtered, sort, columns]);

  const pageCount = Math.max(1, Math.ceil(sorted.length / pageSize));
  const currentPage = Math.min(page, pageCount - 1);
  const visible = sorted.slice(currentPage * pageSize, currentPage * pageSize + pageSize);

  function toggleSort(key: string) {
    setPage(0);
    setSort((current) =>
      current?.key === key
        ? { key, direction: current.direction === "asc" ? "desc" : "asc" }
        : { key, direction: "asc" },
    );
  }

  function exportCsv() {
    const blob = new Blob([toCsv(columns, sorted)], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "export.csv";
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="grid gap-3">
      {(searchable || sorted.length > 0) && (
        <div className="flex flex-wrap items-center gap-2">
          {searchable && (
            <Input
              aria-label="Search"
              placeholder="Search..."
              className="max-w-xs"
              value={query}
              onChange={(event) => {
                setQuery(event.target.value);
                setPage(0);
              }}
            />
          )}
          {sorted.length > 0 && (
            <Button variant="secondary" onClick={exportCsv} aria-label="Export CSV">
              <Download size={14} className="mr-1" /> CSV
            </Button>
          )}
          <span className="text-xs text-muted">{sorted.length} row(s)</span>
        </div>
      )}

      {loading ? (
        <TableSkeleton columns={columns.length} />
      ) : sorted.length === 0 ? (
        <EmptyState title={emptyTitle} description={emptyDescription} />
      ) : (
        <>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-sm">
              <thead className="sticky top-0 bg-surface">
                <tr className="border-b border-line text-left text-muted">
                  {columns.map((column) => (
                    <th key={column.key} scope="col" className="px-2 py-2">
                      {column.sortable ? (
                        <button
                          type="button"
                          onClick={() => toggleSort(column.key)}
                          className="inline-flex items-center gap-1 hover:text-ink"
                          aria-sort={
                            sort?.key === column.key ? (sort.direction === "asc" ? "ascending" : "descending") : "none"
                          }
                        >
                          {column.header}
                          {sort?.key === column.key &&
                            (sort.direction === "asc" ? <ArrowUp size={12} /> : <ArrowDown size={12} />)}
                        </button>
                      ) : (
                        column.header
                      )}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {visible.map((row) => (
                  <tr
                    key={rowKey(row)}
                    onClick={onRowClick ? () => onRowClick(row) : undefined}
                    className={cn("border-b border-line/60", onRowClick && "cursor-pointer hover:bg-canvas")}
                  >
                    {columns.map((column) => (
                      <td key={column.key} className="px-2 py-2">
                        {column.render ? column.render(row) : String(rawValue(row, column) ?? "—")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {pageCount > 1 && (
            <div className="flex items-center justify-end gap-2 text-sm">
              <Button variant="secondary" disabled={currentPage === 0} onClick={() => setPage(currentPage - 1)}>
                Previous
              </Button>
              <span className="text-muted">
                Page {currentPage + 1} of {pageCount}
              </span>
              <Button variant="secondary" disabled={currentPage >= pageCount - 1} onClick={() => setPage(currentPage + 1)}>
                Next
              </Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
