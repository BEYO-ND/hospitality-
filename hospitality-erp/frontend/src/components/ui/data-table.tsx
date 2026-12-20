import { ArrowDown, ArrowUp, Check, ChevronDown, ChevronLeft, ChevronRight, Columns3, Download, Search } from "lucide-react";
import { Fragment, useEffect, useMemo, useState } from "react";
import { cn } from "../../lib/utils";
import { useIsMobile } from "../../lib/use-media-query";
import { Button } from "./button";
import { EmptyState } from "../feedback/empty-state";
import { Input } from "./input";
import { TableSkeleton } from "./skeleton";

export interface FilterDef {
  key: string;
  label: string;
  options: { value: string; label: string }[];
}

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
  storageKey?: string;
  filters?: FilterDef[];
  selectable?: boolean;
  rowError?: (row: T) => string | null;
  bulkActions?: (selectedRows: T[], clear: () => void) => React.ReactNode;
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
    columns.map((column) => csvCell(String(column.csv ? column.csv(row) : (rawValue(row, column) ?? "")))).join(","),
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
  storageKey,
  filters,
  selectable = false,
  rowError,
  bulkActions,
}: Props<T>) {
  const [query, setQuery] = useState(() => (storageKey ? (localStorage.getItem(`${storageKey}:query`) ?? "") : ""));
  useEffect(() => {
    if (storageKey) {
      localStorage.setItem(`${storageKey}:query`, query);
    }
  }, [query, storageKey]);
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const [activeFilters, setActiveFilters] = useState<Record<string, string[]>>({});
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const isMobile = useIsMobile();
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

  const chipFiltered = useMemo(
    () =>
      filtered.filter((row) =>
        Object.entries(activeFilters).every(
          ([key, values]) =>
            values.length === 0 || values.includes(String((row as Record<string, unknown>)[key] ?? "")),
        ),
      ),
    [filtered, activeFilters],
  );

  const sorted = useMemo(() => {
    if (!sort) {
      return chipFiltered;
    }
    const column = columns.find((item) => item.key === sort.key);
    if (!column) {
      return chipFiltered;
    }
    return [...chipFiltered].sort((a, b) => {
      const left = String(rawValue(a, column) ?? "");
      const right = String(rawValue(b, column) ?? "");
      const result = left.localeCompare(right, undefined, { numeric: true });
      return sort.direction === "asc" ? result : -result;
    });
  }, [chipFiltered, sort, columns]);

  const pageCount = Math.max(1, Math.ceil(sorted.length / pageSize));
  const currentPage = Math.min(page, pageCount - 1);
  const visible = sorted.slice(currentPage * pageSize, currentPage * pageSize + pageSize);
  const visibleColumns = columns.filter((column) => !hidden.has(column.key));
  const pageKeys = visible.map(rowKey);
  const allOnPageSelected = pageKeys.length > 0 && pageKeys.every((key) => selected.has(key));
  const selectedRows = rows.filter((row) => selected.has(rowKey(row)));

  function toggleColumn(key: string) {
    setHidden((current) => {
      const next = new Set(current);
      if (next.has(key)) {
        next.delete(key);
      } else if (columns.length - next.size > 1) {
        next.add(key);
      }
      return next;
    });
  }

  function toggleRow(key: string) {
    setSelected((current) => {
      const next = new Set(current);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
      }
      return next;
    });
  }

  function togglePage() {
    setSelected((current) => {
      const next = new Set(current);
      if (allOnPageSelected) {
        pageKeys.forEach((key) => next.delete(key));
      } else {
        pageKeys.forEach((key) => next.add(key));
      }
      return next;
    });
  }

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
            <div className="relative w-full max-w-xs">
              <Search
                size={15}
                aria-hidden="true"
                className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
              />
              <Input
                aria-label="Search"
                placeholder="Search..."
                className="pl-9"
                value={query}
                onChange={(event) => {
                  setQuery(event.target.value);
                  setPage(0);
                }}
              />
            </div>
          )}
          <div className="ml-auto flex flex-wrap items-center gap-2">
            {sorted.length > 0 && (
              <Button variant="secondary" onClick={exportCsv} aria-label="Export CSV">
                <Download size={14} aria-hidden="true" />
                <span className="hidden sm:inline">CSV</span>
              </Button>
            )}
            <details className="relative">
              <summary className="flex cursor-pointer list-none items-center gap-1.5 rounded-control border border-line bg-surface px-3 py-2 text-sm font-medium text-ink transition-colors hover:border-brand/40 hover:bg-brand-soft/40 [&::-webkit-details-marker]:hidden">
                <Columns3 size={14} aria-hidden="true" />
                Columns
                <ChevronDown size={12} aria-hidden="true" className="text-muted" />
              </summary>
              <div className="absolute right-0 z-20 mt-1 grid w-44 animate-fade-in gap-0.5 rounded-control border border-line bg-surface p-1.5 shadow-lift">
                {columns.map((column) => (
                  <label
                    key={column.key}
                    className="flex cursor-pointer items-center gap-2 rounded-control px-2 py-1.5 text-sm transition-colors hover:bg-brand-soft/50"
                  >
                    <input
                      type="checkbox"
                      className="accent-brand"
                      checked={!hidden.has(column.key)}
                      onChange={() => toggleColumn(column.key)}
                    />
                    {column.header}
                  </label>
                ))}
              </div>
            </details>
            <span className="rounded-full bg-canvas px-2.5 py-1 text-xs font-medium text-muted">
              {sorted.length} rows
            </span>
          </div>
        </div>
      )}

      {filters && filters.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5">
          {filters.flatMap((filter) =>
            filter.options.map((option) => {
              const active = (activeFilters[filter.key] ?? []).includes(option.value);
              return (
                <button
                  key={`${filter.key}:${option.value}`}
                  type="button"
                  aria-pressed={active}
                  onClick={() =>
                    setActiveFilters((current) => {
                      const selectedValues = current[filter.key] ?? [];
                      const next = active
                        ? selectedValues.filter((value) => value !== option.value)
                        : [...selectedValues, option.value];
                      return { ...current, [filter.key]: next };
                    })
                  }
                  className={cn(
                    "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition-all duration-150",
                    active
                      ? "border-brand/30 bg-brand-soft text-brand-strong shadow-sm"
                      : "border-line bg-surface text-muted hover:border-brand/30 hover:text-ink",
                  )}
                >
                  {active && <Check size={11} aria-hidden="true" />}
                  {filter.label}: {option.label}
                </button>
              );
            }),
          )}
          {Object.values(activeFilters).some((values) => values.length > 0) && (
            <button
              type="button"
              className="ml-1 text-xs font-medium text-brand-strong hover:underline"
              onClick={() => setActiveFilters({})}
            >
              Clear filters
            </button>
          )}
        </div>
      )}

      {selectable && selected.size > 0 && (
        <div className="flex animate-fade-up flex-wrap items-center gap-2 rounded-control border border-brand/25 bg-brand-soft px-3 py-2 text-sm text-brand-strong motion-reduce:animate-none">
          <span className="font-medium">{selected.size} selected</span>
          {bulkActions?.(selectedRows, () => setSelected(new Set()))}
          <Button variant="ghost" className="ml-auto" onClick={() => setSelected(new Set())}>
            Clear
          </Button>
        </div>
      )}

      {loading ? (
        <TableSkeleton columns={columns.length} />
      ) : sorted.length === 0 ? (
        <EmptyState title={emptyTitle} description={emptyDescription} />
      ) : (
        <>
          {isMobile ? (
            <ul className="grid gap-2">
              {visible.map((row) => {
                const key = rowKey(row);
                return (
                  <li
                    key={key}
                    className="rounded-card border border-line bg-surface p-3 shadow-[0_1px_2px_rgba(38,53,45,0.04)] transition-colors hover:border-brand/30"
                  >
                    <dl className="grid gap-1.5 text-sm">
                      {visibleColumns.map((column) => (
                        <div key={column.key} className="flex items-start justify-between gap-3">
                          <dt className="text-xs font-medium uppercase tracking-wide text-muted">{column.header}</dt>
                          <dd className="text-right">
                            {column.render ? column.render(row) : String(rawValue(row, column) ?? "—")}
                          </dd>
                        </div>
                      ))}
                    </dl>
                    {rowError?.(row) && (
                      <p role="alert" className="mt-2 text-xs text-danger">
                        {rowError(row)}
                      </p>
                    )}
                    {selectable && (
                      <label className="mt-2 flex items-center gap-2 text-xs text-muted">
                        <input
                          type="checkbox"
                          className="accent-brand"
                          aria-label={`Select row ${key}`}
                          checked={selected.has(key)}
                          onChange={() => toggleRow(key)}
                        />
                        Select
                      </label>
                    )}
                  </li>
                );
              })}
            </ul>
          ) : (
            <div className="overflow-x-auto rounded-card border border-line/70">
              <table className="w-full border-collapse text-sm">
                <thead className="sticky top-0 z-10 border-b border-line bg-surface/95 backdrop-blur">
                  <tr className="text-left">
                    {selectable && (
                      <th scope="col" className="w-10 px-2 py-2.5">
                        <input
                          type="checkbox"
                          className="accent-brand"
                          aria-label="Select all rows on this page"
                          checked={allOnPageSelected}
                          onChange={togglePage}
                        />
                      </th>
                    )}
                    {visibleColumns.map((column) => (
                      <th
                        key={column.key}
                        scope="col"
                        className="px-2 py-2.5"
                        aria-sort={
                          column.sortable
                            ? sort?.key === column.key
                              ? sort.direction === "asc"
                                ? "ascending"
                                : "descending"
                              : "none"
                            : undefined
                        }
                      >
                        {column.sortable ? (
                          <button
                            type="button"
                            onClick={() => toggleSort(column.key)}
                            className="group inline-flex items-center gap-1 transition-colors hover:text-ink"
                          >
                            {column.header}
                            {sort?.key === column.key ? (
                              sort.direction === "asc" ? (
                                <ArrowUp size={12} aria-hidden="true" />
                              ) : (
                                <ArrowDown size={12} aria-hidden="true" />
                              )
                            ) : (
                              <ArrowUp
                                size={12}
                                aria-hidden="true"
                                className="opacity-0 transition-opacity group-hover:opacity-40"
                              />
                            )}
                          </button>
                        ) : (
                          column.header
                        )}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {visible.map((row) => {
                    const key = rowKey(row);
                    const rowErrorText = rowError?.(row);
                    return (
                      <Fragment key={key}>
                        <tr
                          onClick={onRowClick ? () => onRowClick(row) : undefined}
                          className={cn(
                            "border-b border-line/60 last:border-0",
                            onRowClick && "cursor-pointer",
                          )}
                        >
                          {selectable && (
                            <td className="w-10 px-2 py-2.5" onClick={(event) => event.stopPropagation()}>
                              <input
                                type="checkbox"
                                className="accent-brand"
                                aria-label={`Select row ${key}`}
                                checked={selected.has(key)}
                                onChange={() => toggleRow(key)}
                              />
                            </td>
                          )}
                          {visibleColumns.map((column) => (
                            <td key={column.key} className="px-2 py-2.5">
                              {column.render ? column.render(row) : String(rawValue(row, column) ?? "—")}
                            </td>
                          ))}
                        </tr>
                        {rowErrorText && (
                          <tr className="bg-danger/5">
                            <td colSpan={visibleColumns.length + (selectable ? 1 : 0)} className="px-2 py-1 text-xs">
                              <span role="alert" className="text-danger">
                                {rowErrorText}
                              </span>
                            </td>
                          </tr>
                        )}
                      </Fragment>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
          {pageCount > 1 && (
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs text-muted">
                Page {currentPage + 1} of {pageCount}
              </span>
              <div className="flex items-center gap-2">
                <Button
                  variant="secondary"
                  aria-label="Previous page"
                  disabled={currentPage === 0}
                  onClick={() => setPage(currentPage - 1)}
                >
                  <ChevronLeft size={14} aria-hidden="true" />
                  Previous
                </Button>
                <Button
                  variant="secondary"
                  aria-label="Next page"
                  disabled={currentPage >= pageCount - 1}
                  onClick={() => setPage(currentPage + 1)}
                >
                  Next
                  <ChevronRight size={14} aria-hidden="true" />
                </Button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
