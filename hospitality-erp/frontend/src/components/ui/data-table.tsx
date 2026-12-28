import {
  AlignJustify,
  ArrowDown,
  ArrowUp,
  Bookmark,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Columns3,
  Download,
  FileSpreadsheet,
  List,
  Loader2,
  Plus,
  Printer,
  Search,
  Trash2,
  X,
} from "lucide-react";
import { Fragment, useEffect, useMemo, useRef, useState } from "react";
import { ICON } from "../../lib/icons";
import { cn } from "../../lib/utils";
import { t } from "../../i18n/messages";
import { useIsMobile } from "../../lib/use-media-query";
import { useHashParam } from "../../lib/use-hash-route";
import { useSessionStore } from "../../store/session";
import { Button } from "./button";
import { EmptyState } from "../feedback/empty-state";
import { ConfirmDialog } from "./confirm-dialog";
import { PrintSection } from "./print-section";
import { Input } from "./input";
import { TableSkeleton } from "./skeleton";
import { toast } from "./toast";

export interface FilterOption<T> {
  value: string;
  label: string;
  /** Overrides value equality, e.g. date ranges or "needs attention" presets. */
  match?: (row: T) => boolean;
}

export interface FilterDef<T> {
  key: string;
  label: string;
  options: FilterOption<T>[];
}

export interface Column<T> {
  key: string;
  header: string;
  sortable?: boolean;
  render?: (row: T) => React.ReactNode;
  csv?: (row: T) => string;
}

interface ServerPagination {
  /** Zero-based page index owned by the caller. */
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (page: number) => void;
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
  /** Verb-led next step rendered inside the empty state. */
  emptyAction?: React.ReactNode;
  onRowClick?: (row: T) => void;
  /** Enables persistence of search, columns, density and saved views for this table. */
  storageKey?: string;
  filters?: FilterDef<T>[];
  selectable?: boolean;
  rowError?: (row: T) => string | null;
  bulkActions?: (selectedRows: T[], clear: () => void) => React.ReactNode;
  /**
   * Server-side pagination. When set, `rows` are the current page exactly as
   * returned by the API and search/filter/sort apply to that page only.
   */
  serverPagination?: ServerPagination;
  /** Keeps the first column visible while the table scrolls horizontally. */
  stickyFirstColumn?: boolean;
  /** Screen-reader caption describing the table contents. */
  caption?: string;
  /** Column keys that can be edited in place (requires onCellEdit). */
  editableColumns?: string[];
  /** Persists a cell edit; a rejected promise reverts the cell and shows its message. */
  onCellEdit?: (row: T, column: Column<T>, value: string) => Promise<void> | void;
  /** Column key whose values group rows under collapsible headers. */
  groupBy?: string;
  /** Renders an inline preview row under the row when expanded. */
  renderExpanded?: (row: T) => React.ReactNode;
  /** j/k row navigation with Enter to open (enabled when onRowClick is set). */
  keyboardRows?: boolean;
  /** Optional inline style per row (for example a view-transition-name). */
  rowStyle?: (row: T) => React.CSSProperties | undefined;
  /** Hides export, print, density, column and saved-view controls (embedded tables). */
  minimal?: boolean;
  /** Splits rows into pages; disable to render every row (embedded/print views). */
  paginate?: boolean;
}

interface SavedView {
  query: string;
  filters: Record<string, string[]>;
  sort: { key: string; direction: "asc" | "desc" } | null;
  hidden: string[];
  order: string[];
}

type Density = "comfortable" | "compact";

type SortState = { key: string; direction: "asc" | "desc" } | null;

function parseSort(token: string): SortState {
  if (!token) {
    return null;
  }
  const [key, direction] = token.split(":");
  return key && (direction === "asc" || direction === "desc") ? { key, direction } : null;
}

function serializeSort(sort: SortState): string {
  return sort ? `${sort.key}:${sort.direction}` : "";
}

function parseFilters(token: string): Record<string, string[]> {
  if (!token) {
    return {};
  }
  try {
    const parsed = JSON.parse(token) as Record<string, string[]>;
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}

function serializeFilters(filters: Record<string, string[]>): string {
  return Object.keys(filters).length ? JSON.stringify(filters) : "";
}

function readStored<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function writeStored(key: string, value: unknown): void {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Storage may be unavailable (private mode): persistence is best-effort.
  }
}

function rawValue<T>(row: T, column: Column<T>): unknown {
  return (row as Record<string, unknown>)[column.key];
}

function csvCell(value: string): string {
  return /[",\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value;
}

function escapeHtml(value: string): string {
  return value.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
}

export function toCsv<T>(columns: Column<T>[], rows: T[]): string {
  const header = columns.map((column) => csvCell(column.header)).join(",");
  const lines = rows.map((row) =>
    columns.map((column) => csvCell(String(column.csv ? column.csv(row) : (rawValue(row, column) ?? "")))).join(","),
  );
  return [header, ...lines].join("\n");
}

/** Spreadsheet-compatible HTML table (opens in Excel and Sheets as .xls). */
export function toExcelHtml<T>(columns: Column<T>[], rows: T[]): string {
  const header = columns.map((column) => `<th>${escapeHtml(column.header)}</th>`).join("");
  const body = rows
    .map(
      (row) =>
        `<tr>${columns
          .map(
            (column) => `<td>${escapeHtml(String(column.csv ? column.csv(row) : (rawValue(row, column) ?? "")))}</td>`,
          )
          .join("")}</tr>`,
    )
    .join("");
  return `<html><head><meta charset="utf-8"></head><body><table><thead><tr>${header}</tr></thead><tbody>${body}</tbody></table></body></html>`;
}

/** Empty values are quiet; real values keep full contrast. */
function CellValue({ value }: { value: unknown }) {
  const text = value === null || value === undefined || value === "" ? null : String(value);
  if (text === null) {
    return <span className="text-muted/60">—</span>;
  }
  return <>{text}</>;
}

export function DataTable<T>({
  columns,
  rows,
  rowKey,
  loading = false,
  searchable = false,
  searchText,
  pageSize = 10,
  emptyTitle = "No records yet",
  emptyDescription = "Adjust your filters, or add the first record.",
  emptyAction,
  onRowClick,
  storageKey,
  filters,
  selectable = false,
  rowError,
  bulkActions,
  serverPagination,
  stickyFirstColumn = false,
  caption,
  editableColumns,
  onCellEdit,
  groupBy,
  renderExpanded,
  keyboardRows = true,
  rowStyle,
  minimal = false,
  paginate = true,
}: Props<T>) {
  /* ----------------------------- State ----------------------------- */

  // Preferences are per user (membership) and per table, not per browser.
  const membershipId = useSessionStore((state) => state.session?.membership_id ?? "anonymous");
  const storagePrefix = storageKey ? `${membershipId}:${storageKey}` : null;
  // Visible table state lives in the hash too, so refresh and shared links keep the view.
  const urlKey = storageKey ?? "table";
  const syncUrl = Boolean(storageKey);

  const [query, setQuery] = useHashParam(
    `${urlKey}.q`,
    storagePrefix ? (localStorage.getItem(`${storagePrefix}:query`) ?? "") : "",
    syncUrl,
  );
  const [debouncedQuery, setDebouncedQuery] = useState(query);
  useEffect(() => {
    const timeout = setTimeout(() => setDebouncedQuery(query), 250);
    return () => clearTimeout(timeout);
  }, [query]);
  const searching = query !== debouncedQuery;
  useEffect(() => {
    if (storagePrefix) {
      localStorage.setItem(`${storagePrefix}:query`, query);
    }
  }, [query, storagePrefix]);

  const [hidden, setHidden] = useState<Set<string>>(
    () => new Set(storagePrefix ? readStored<string[]>(`${storagePrefix}:hidden`, []) : []),
  );
  const [order, setOrder] = useState<string[]>(() => {
    const keys = columns.map((column) => column.key);
    const stored = storagePrefix ? readStored<string[]>(`${storagePrefix}:order`, []) : [];
    return [...stored.filter((key) => keys.includes(key)), ...keys.filter((key) => !stored.includes(key))];
  });
  const [widths, setWidths] = useState<Record<string, number>>(() =>
    storagePrefix ? readStored(`${storagePrefix}:widths`, {}) : {},
  );
  const [density, setDensity] = useState<Density>(() =>
    storagePrefix ? readStored<Density>(`${storagePrefix}:density`, "comfortable") : "comfortable",
  );
  const [views, setViews] = useState<Record<string, SavedView>>(() =>
    storagePrefix ? readStored<Record<string, SavedView>>(`${storagePrefix}:views`, {}) : {},
  );
  const [pageSizeState, setPageSizeState] = useState<number>(() =>
    storagePrefix ? readStored<number>(`${storagePrefix}:pageSize`, pageSize) : pageSize,
  );
  const [viewName, setViewName] = useState("");
  const [viewToDelete, setViewToDelete] = useState<string | null>(null);
  const viewsMenuRef = useRef<HTMLDetailsElement>(null);

  useEffect(() => {
    if (storagePrefix) writeStored(`${storagePrefix}:hidden`, [...hidden]);
  }, [hidden, storagePrefix]);
  useEffect(() => {
    if (storagePrefix) writeStored(`${storagePrefix}:order`, order);
  }, [order, storagePrefix]);
  useEffect(() => {
    if (storagePrefix) writeStored(`${storagePrefix}:widths`, widths);
  }, [widths, storagePrefix]);
  useEffect(() => {
    if (storagePrefix) writeStored(`${storagePrefix}:density`, density);
  }, [density, storagePrefix]);
  useEffect(() => {
    if (storagePrefix) writeStored(`${storagePrefix}:views`, views);
  }, [views, storagePrefix]);
  useEffect(() => {
    if (storagePrefix) writeStored(`${storagePrefix}:pageSize`, pageSizeState);
  }, [pageSizeState, storagePrefix]);

  const [filtersToken, setFiltersToken] = useHashParam(
    `${urlKey}.f`,
    storagePrefix ? serializeFilters(readStored(`${storagePrefix}:filters`, {})) : "",
    syncUrl,
  );
  const activeFilters = useMemo(() => parseFilters(filtersToken), [filtersToken]);
  const setActiveFilters = (
    next: Record<string, string[]> | ((current: Record<string, string[]>) => Record<string, string[]>),
  ) => {
    const value = typeof next === "function" ? next(activeFilters) : next;
    setFiltersToken(serializeFilters(value));
  };
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const isMobile = useIsMobile();
  const [sortToken, setSortToken] = useHashParam(
    `${urlKey}.sort`,
    serializeSort(storagePrefix ? readStored<SortState>(`${storagePrefix}:sort`, null) : null),
    syncUrl,
  );
  const sort = useMemo(() => parseSort(sortToken), [sortToken]);
  const setSort = (next: SortState | ((current: SortState) => SortState)) => {
    const value = typeof next === "function" ? next(sort) : next;
    setSortToken(serializeSort(value));
  };
  const [pageToken, setPageToken] = useHashParam(`${urlKey}.p`, "0", syncUrl);
  const page = Math.max(0, Number(pageToken) || 0);
  const setPage = (next: number) => setPageToken(String(Math.max(0, next)));

  useEffect(() => {
    if (storagePrefix) writeStored(`${storagePrefix}:filters`, activeFilters);
  }, [activeFilters, storagePrefix]);
  useEffect(() => {
    if (storagePrefix) writeStored(`${storagePrefix}:sort`, sort);
  }, [sort, storagePrefix]);

  // Inline editing, grouping, expansion, keyboard navigation and printing.
  const [editing, setEditing] = useState<{ key: string; column: string } | null>(null);
  const [savingCell, setSavingCell] = useState<string | null>(null);
  const [cellErrors, setCellErrors] = useState<Record<string, string>>({});
  const [collapsedGroups, setCollapsedGroups] = useState<Set<string>>(new Set());
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const [activeRow, setActiveRow] = useState(-1);
  const [printing, setPrinting] = useState(false);

  /* --------------------------- Derivation --------------------------- */

  const filtered = useMemo(() => {
    if (!debouncedQuery) {
      return rows;
    }
    const needle = debouncedQuery.trim().toLowerCase();
    if (!needle) {
      return rows;
    }
    return rows.filter((row) => {
      const haystack = searchText
        ? searchText(row)
        : columns.map((column) => String(rawValue(row, column) ?? "")).join(" ");
      return haystack.toLowerCase().includes(needle);
    });
  }, [rows, debouncedQuery, searchText, columns]);

  const chipFiltered = useMemo(
    () =>
      filtered.filter((row) =>
        Object.entries(activeFilters).every(([key, values]) => {
          if (values.length === 0) {
            return true;
          }
          const definition = filters?.find((filter) => filter.key === key);
          const raw = (row as Record<string, unknown>)[key];
          // List-valued fields (e.g. role codes) match when any value is chosen.
          const rowValues = Array.isArray(raw) ? raw.map(String) : [String(raw ?? "")];
          return values.some((value) => {
            const option = definition?.options.find((item) => item.value === value);
            return option?.match ? option.match(row) : rowValues.includes(value);
          });
        }),
      ),
    [filtered, activeFilters, filters],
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

  const orderedColumns = order
    .map((key) => columns.find((column) => column.key === key))
    .filter((column): column is Column<T> => !!column);
  const visibleColumns = orderedColumns.filter((column) => !hidden.has(column.key));
  const sortableColumns = visibleColumns.filter((column) => column.sortable);

  const paging = serverPagination;
  const paginated = paging ? true : paginate;
  const effectivePageSize = paging ? paging.pageSize : pageSizeState;
  const totalRows = paging ? paging.total : sorted.length;
  const pageCount = paginated ? Math.max(1, Math.ceil(totalRows / effectivePageSize)) : 1;
  const currentPage = paging ? paging.page : paginated ? Math.min(page, pageCount - 1) : 0;
  const visible = paging
    ? sorted
    : paginated
      ? sorted.slice(currentPage * effectivePageSize, currentPage * effectivePageSize + effectivePageSize)
      : sorted;
  const rangeStart = totalRows === 0 ? 0 : currentPage * effectivePageSize + 1;
  const rangeEnd = Math.min((currentPage + 1) * effectivePageSize, totalRows);
  const pageKeys = visible.map(rowKey);
  const allOnPageSelected = pageKeys.length > 0 && pageKeys.every((key) => selected.has(key));
  const selectedRows = rows.filter((row) => selected.has(rowKey(row)));

  const groupedRows = useMemo(() => {
    if (!groupBy) {
      return null;
    }
    const map = new Map<string, T[]>();
    for (const row of visible) {
      const value = String((row as Record<string, unknown>)[groupBy] ?? "—");
      map.set(value, [...(map.get(value) ?? []), row]);
    }
    return [...map.entries()];
  }, [groupBy, visible]);

  const columnCount = visibleColumns.length + (selectable ? 1 : 0) + (renderExpanded ? 1 : 0);
  const stickyOffset = selectable ? "left-10" : "left-0";

  /* ----------------------------- Actions ---------------------------- */

  function goToPage(next: number) {
    const clamped = Math.max(0, Math.min(next, pageCount - 1));
    if (paging) {
      paging.onPageChange(clamped);
    } else {
      setPage(clamped);
    }
  }

  function jumpToPage(input: HTMLInputElement) {
    const next = Number(input.value);
    if (Number.isInteger(next) && next >= 1 && next <= pageCount) {
      goToPage(next - 1);
    } else {
      input.value = String(currentPage + 1);
    }
  }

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

  function moveColumn(key: string, direction: -1 | 1) {
    setOrder((current) => {
      const index = current.indexOf(key);
      const target = index + direction;
      if (index < 0 || target < 0 || target >= current.length) {
        return current;
      }
      const next = [...current];
      [next[index], next[target]] = [next[target], next[index]];
      return next;
    });
  }

  function startResize(key: string, event: React.MouseEvent<HTMLSpanElement>) {
    event.preventDefault();
    event.stopPropagation();
    const header = event.currentTarget.parentElement as HTMLElement | null;
    const startX = event.clientX;
    const startWidth = widths[key] ?? header?.offsetWidth ?? 120;
    function onMove(moveEvent: MouseEvent) {
      const next = Math.max(80, Math.round(startWidth + moveEvent.clientX - startX));
      setWidths((current) => ({ ...current, [key]: next }));
    }
    function onUp() {
      document.removeEventListener("mousemove", onMove);
      document.removeEventListener("mouseup", onUp);
    }
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", onUp);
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
    setSort((current) => {
      if (current?.key !== key) {
        return { key, direction: "asc" };
      }
      return current.direction === "asc" ? { key, direction: "desc" } : null;
    });
  }

  function toggleGroup(group: string) {
    setCollapsedGroups((current) => {
      const next = new Set(current);
      if (next.has(group)) {
        next.delete(group);
      } else {
        next.add(group);
      }
      return next;
    });
  }

  function toggleExpanded(key: string) {
    setExpanded((current) => {
      const next = new Set(current);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
      }
      return next;
    });
  }

  async function saveCell(row: T, column: Column<T>, value: string) {
    if (!onCellEdit) {
      return;
    }
    const key = rowKey(row);
    const original = String(rawValue(row, column) ?? "");
    if (value === original) {
      setEditing(null);
      return;
    }
    setSavingCell(`${key}:${column.key}`);
    try {
      await onCellEdit(row, column, value);
      setEditing(null);
      setCellErrors((current) => {
        const next = { ...current };
        delete next[key];
        return next;
      });
    } catch (error) {
      setCellErrors((current) => ({
        ...current,
        [key]: error instanceof Error ? error.message : "Could not save",
      }));
    } finally {
      setSavingCell(null);
    }
  }

  function download(name: string, content: string, type: string) {
    const blob = new Blob([content], { type });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    link.click();
    URL.revokeObjectURL(url);
  }

  function exportCsv() {
    download("export.csv", toCsv(columns, sorted), "text/csv;charset=utf-8");
  }

  function exportExcel() {
    download("export.xls", toExcelHtml(columns, sorted), "application/vnd.ms-excel;charset=utf-8");
  }

  useEffect(() => {
    if (!printing) {
      return;
    }
    const timeout = setTimeout(() => window.print(), 50);
    const done = () => setPrinting(false);
    window.addEventListener("afterprint", done);
    return () => {
      clearTimeout(timeout);
      window.removeEventListener("afterprint", done);
    };
  }, [printing]);

  // j/k row navigation with Enter to open.
  useEffect(() => {
    if (!onRowClick || !keyboardRows) {
      return;
    }
    const openRow = onRowClick;
    function onKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      if (target && (["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName) || target.isContentEditable)) {
        return;
      }
      if (event.metaKey || event.ctrlKey || event.altKey) {
        return;
      }
      if (event.key === "j" || event.key === "ArrowDown") {
        event.preventDefault();
        setActiveRow((index) => Math.min(index + 1, visible.length - 1));
      } else if (event.key === "k" || event.key === "ArrowUp") {
        event.preventDefault();
        setActiveRow((index) => Math.max(index - 1, 0));
      } else if (event.key === "Enter" && activeRow >= 0 && visible[activeRow]) {
        openRow(visible[activeRow]);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onRowClick, keyboardRows, visible, activeRow]);

  function saveView(event: React.FormEvent) {
    event.preventDefault();
    const name = viewName.trim();
    if (!name) {
      return;
    }
    setViews((current) => ({
      ...current,
      [name]: { query, filters: activeFilters, sort, hidden: [...hidden], order },
    }));
    setViewName("");
  }

  function applyView(name: string) {
    const view = views[name];
    if (!view) {
      return;
    }
    setQuery(view.query);
    setActiveFilters(view.filters);
    setSort(view.sort);
    setHidden(new Set(view.hidden));
    setOrder(view.order);
    setPage(0);
    viewsMenuRef.current?.removeAttribute("open");
  }

  function deleteView(name: string) {
    const removed = views[name];
    setViews((current) => {
      const next = { ...current };
      delete next[name];
      return next;
    });
    if (removed) {
      toast(t("ui.viewDeleted", { name }), "info", {
        label: t("ui.undo"),
        onClick: () => setViews((current) => ({ ...current, [name]: removed })),
      });
    }
  }

  /* ----------------------------- Render ----------------------------- */

  const cellPadding = density === "compact" ? "px-2 py-1.5" : "px-2 py-2.5";
  const hasViews = Object.keys(views).length > 0;

  function renderRow(row: T, index: number) {
    const key = rowKey(row);
    const rowErrorText = rowError?.(row) ?? cellErrors[key];
    return (
      <Fragment key={key}>
        <tr
          style={rowStyle?.(row)}
          onClick={onRowClick ? () => onRowClick(row) : undefined}
          className={cn(
            "group border-b border-line/60 last:border-0",
            onRowClick && "cursor-pointer",
            index === activeRow && "bg-brand-soft/30 ring-1 ring-inset ring-brand/40",
          )}
        >
          {renderExpanded && (
            <td className={cn(cellPadding, "w-8")} onClick={(event) => event.stopPropagation()}>
              <button
                type="button"
                aria-label={expanded.has(key) ? t("ui.collapseRow") : t("ui.expandRow")}
                aria-expanded={expanded.has(key)}
                onClick={() => toggleExpanded(key)}
                className="rounded p-0.5 text-muted transition-colors hover:bg-canvas hover:text-ink"
              >
                <ChevronRight
                  size={ICON.sm}
                  aria-hidden="true"
                  className={cn("transition-transform duration-200", expanded.has(key) && "rotate-90")}
                />
              </button>
            </td>
          )}
          {selectable && (
            <td
              className={cn(
                cellPadding,
                "w-10",
                stickyFirstColumn && "sticky left-0 z-[5] bg-surface group-hover:bg-brand-soft/25",
              )}
              onClick={(event) => event.stopPropagation()}
            >
              <input
                type="checkbox"
                className="accent-brand"
                aria-label={t("ui.selectRow", { key })}
                checked={selected.has(key)}
                onChange={() => toggleRow(key)}
              />
            </td>
          )}
          {visibleColumns.map((column, columnIndex) => {
            const editable = !!onCellEdit && !!editableColumns?.includes(column.key);
            const isEditing = editing?.key === key && editing.column === column.key;
            const isSaving = savingCell === `${key}:${column.key}`;
            return (
              <td
                key={column.key}
                onDoubleClick={
                  editable
                    ? (event) => {
                        event.stopPropagation();
                        setEditing({ key, column: column.key });
                      }
                    : undefined
                }
                className={cn(
                  cellPadding,
                  editable && "cursor-text",
                  stickyFirstColumn &&
                    columnIndex === 0 &&
                    cn("sticky z-[5] bg-surface group-hover:bg-brand-soft/25", stickyOffset),
                )}
              >
                {isEditing ? (
                  <input
                    ref={(element) => element?.focus()}
                    defaultValue={String(rawValue(row, column) ?? "")}
                    aria-label={t("ui.editHeader", { header: column.header })}
                    className="w-full rounded border border-brand bg-surface px-1.5 py-0.5 text-sm outline-none ring-2 ring-brand/20"
                    onKeyDown={(event) => {
                      if (event.key === "Enter") {
                        void saveCell(row, column, event.currentTarget.value);
                      } else if (event.key === "Escape") {
                        setEditing(null);
                      }
                    }}
                    onBlur={(event) => void saveCell(row, column, event.currentTarget.value)}
                  />
                ) : isSaving ? (
                  <span className="flex items-center gap-1 text-xs text-muted">
                    <Loader2 size={12} aria-hidden="true" className="animate-spin" />
                    {t("ui.saving")}
                  </span>
                ) : column.render ? (
                  column.render(row)
                ) : (
                  <CellValue value={rawValue(row, column)} />
                )}
              </td>
            );
          })}
        </tr>
        {rowErrorText && (
          <tr className="bg-danger/5">
            <td colSpan={columnCount} className="px-2 py-1 text-xs">
              <span role="alert" className="text-danger">
                {rowErrorText}
              </span>
            </td>
          </tr>
        )}
        {renderExpanded && expanded.has(key) && (
          <tr className="border-b border-line/60 bg-canvas/40">
            <td colSpan={columnCount} className="px-4 py-3 text-sm">
              {renderExpanded(row)}
            </td>
          </tr>
        )}
      </Fragment>
    );
  }

  return (
    <div className="grid gap-3">
      {(searchable || sorted.length > 0) && (
        <div className="flex flex-wrap items-center gap-2">
          {searchable && (
            <div className="relative w-full max-w-xs">
              <Search
                size={ICON.sm}
                aria-hidden="true"
                className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
              />
              <Input
                aria-label={t("ui.search")}
                placeholder={t("ui.searchPlaceholder")}
                className="pl-9 pr-9"
                value={query}
                onChange={(event) => {
                  setQuery(event.target.value);
                  setPage(0);
                }}
                onKeyDown={(event) => {
                  if (event.key === "Escape") {
                    setQuery("");
                  }
                }}
              />
              {searching ? (
                <span
                  role="status"
                  aria-label={t("ui.searching")}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted"
                >
                  <Loader2 size={ICON.sm} aria-hidden="true" className="animate-spin" />
                </span>
              ) : (
                query && (
                  <button
                    type="button"
                    aria-label={t("ui.clearSearch")}
                    onClick={() => setQuery("")}
                    className="absolute right-1.5 top-1/2 grid h-8 w-8 -translate-y-1/2 place-items-center rounded-full text-muted transition-colors hover:bg-canvas hover:text-ink"
                  >
                    <X size={ICON.xs} aria-hidden="true" />
                  </button>
                )
              )}
            </div>
          )}
          <div className="ml-auto flex flex-wrap items-center gap-2">
            {!minimal && sorted.length > 0 && (
              <>
                <Button variant="secondary" onClick={exportCsv} aria-label={t("ui.exportCsv")}>
                  <Download size={ICON.sm} aria-hidden="true" />
                  <span className="hidden sm:inline">CSV</span>
                </Button>
                <Button variant="secondary" onClick={exportExcel} aria-label={t("ui.exportExcel")}>
                  <FileSpreadsheet size={ICON.sm} aria-hidden="true" />
                  <span className="hidden sm:inline">XLS</span>
                </Button>
                <Button variant="secondary" onClick={() => setPrinting(true)} aria-label={t("ui.printTable")}>
                  <Printer size={ICON.sm} aria-hidden="true" />
                </Button>
              </>
            )}
            {!minimal && (
              <Button
                variant="secondary"
                aria-label={density === "compact" ? t("ui.comfortableRows") : t("ui.compactRows")}
                aria-pressed={density === "compact"}
                onClick={() => setDensity((current) => (current === "compact" ? "comfortable" : "compact"))}
              >
                {density === "compact" ? (
                  <AlignJustify size={ICON.sm} aria-hidden="true" />
                ) : (
                  <List size={ICON.sm} aria-hidden="true" />
                )}
              </Button>
            )}
            {!minimal && (
              <details className="relative">
                <summary className="flex min-h-11 cursor-pointer list-none items-center gap-1.5 rounded-full border border-line bg-surface px-3 py-2 text-sm font-medium text-ink sm:min-h-0 transition-colors hover:border-brand/40 hover:bg-brand-soft/40 [&::-webkit-details-marker]:hidden">
                  <Columns3 size={ICON.sm} aria-hidden="true" />
                  {t("ui.columns")}
                  <ChevronDown size={ICON.xs} aria-hidden="true" className="text-muted" />
                </summary>
                <div className="absolute right-0 z-20 mt-1 grid w-56 animate-fade-in gap-0.5 motion-reduce:animate-none rounded-card border border-line bg-surface p-1.5 shadow-overlay">
                  {orderedColumns.map((column) => (
                    <div
                      key={column.key}
                      className="flex items-center gap-1 rounded-control px-1.5 py-1 transition-colors hover:bg-brand-soft/50"
                    >
                      <label className="flex flex-1 cursor-pointer items-center gap-2 text-sm">
                        <input
                          type="checkbox"
                          className="h-4 w-4 accent-brand"
                          checked={!hidden.has(column.key)}
                          onChange={() => toggleColumn(column.key)}
                        />
                        {column.header}
                      </label>
                      <button
                        type="button"
                        aria-label={t("ui.moveLeft", { header: column.header })}
                        disabled={order.indexOf(column.key) === 0}
                        onClick={() => moveColumn(column.key, -1)}
                        className="grid h-7 w-7 place-items-center rounded text-muted transition-colors hover:bg-canvas hover:text-ink disabled:opacity-30"
                      >
                        <ChevronLeft size={ICON.xs} aria-hidden="true" />
                      </button>
                      <button
                        type="button"
                        aria-label={t("ui.moveRight", { header: column.header })}
                        disabled={order.indexOf(column.key) === order.length - 1}
                        onClick={() => moveColumn(column.key, 1)}
                        className="grid h-7 w-7 place-items-center rounded text-muted transition-colors hover:bg-canvas hover:text-ink disabled:opacity-30"
                      >
                        <ChevronRight size={ICON.xs} aria-hidden="true" />
                      </button>
                    </div>
                  ))}
                </div>
              </details>
            )}
            {!minimal && storageKey && (
              <details ref={viewsMenuRef} className="relative">
                <summary className="flex min-h-11 cursor-pointer list-none items-center gap-1.5 rounded-full border border-line bg-surface px-3 py-2 text-sm font-medium text-ink sm:min-h-0 transition-colors hover:border-brand/40 hover:bg-brand-soft/40 [&::-webkit-details-marker]:hidden">
                  <Bookmark size={ICON.sm} aria-hidden="true" />
                  {t("ui.views")}
                  <ChevronDown size={ICON.xs} aria-hidden="true" className="text-muted" />
                </summary>
                <div className="absolute right-0 z-20 mt-1 grid w-64 animate-fade-in gap-2 motion-reduce:animate-none rounded-card border border-line bg-surface p-2 shadow-overlay">
                  <form onSubmit={saveView} className="flex gap-1.5">
                    <Input
                      aria-label={t("ui.viewName")}
                      placeholder={t("ui.saveViewPlaceholder")}
                      className="h-8 min-h-8 text-xs"
                      value={viewName}
                      onChange={(event) => setViewName(event.target.value)}
                    />
                    <Button
                      type="submit"
                      variant="secondary"
                      aria-label={t("ui.saveView")}
                      className="h-8 min-h-8 px-2"
                      disabled={!viewName.trim()}
                    >
                      <Plus size={ICON.sm} aria-hidden="true" />
                    </Button>
                  </form>
                  {hasViews ? (
                    <ul className="grid gap-0.5">
                      {Object.keys(views).map((name) => (
                        <li key={name} className="flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => applyView(name)}
                            className="flex-1 truncate rounded-control px-2 py-1.5 text-left text-sm transition-colors hover:bg-brand-soft/50"
                          >
                            {name}
                          </button>
                          <button
                            type="button"
                            aria-label={t("ui.deleteView", { name })}
                            onClick={() => setViewToDelete(name)}
                            className="rounded p-1 text-muted transition-colors hover:bg-danger/10 hover:text-danger"
                          >
                            <Trash2 size={ICON.xs} aria-hidden="true" />
                          </button>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="px-1 text-xs text-muted">{t("ui.noSavedViews")}</p>
                  )}
                </div>
              </details>
            )}
            <span className="rounded-full bg-canvas px-2.5 py-1 text-xs font-medium text-muted tabular-nums">
              {totalRows === 1 ? t("ui.rowCountOne") : t("ui.rowCount", { count: totalRows })}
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
                  {active && <Check size={ICON.xs} aria-hidden="true" />}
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
              {t("ui.clearFilters")}
            </button>
          )}
        </div>
      )}

      {selectable && selected.size > 0 && (
        <div className="sticky top-0 z-20 flex animate-fade-up flex-wrap items-center gap-2 rounded-control border border-brand/25 bg-brand-soft px-3 py-2 text-sm text-brand-strong shadow-sm motion-reduce:animate-none">
          <span className="font-medium">{t("ui.selectedCount", { count: selected.size })}</span>
          {bulkActions?.(selectedRows, () => setSelected(new Set()))}
          <Button
            variant="secondary"
            onClick={() => download("selected.csv", toCsv(visibleColumns, selectedRows), "text/csv;charset=utf-8")}
          >
            {t("ui.exportSelected")}
          </Button>
          <Button variant="ghost" className="ml-auto" onClick={() => setSelected(new Set())}>
            {t("ui.clear")}
          </Button>
        </div>
      )}

      {loading ? (
        <TableSkeleton columns={columns.length} />
      ) : sorted.length === 0 ? (
        <EmptyState title={emptyTitle} description={emptyDescription} action={emptyAction} />
      ) : (
        <>
          {isMobile ? (
            <>
              {sortableColumns.length > 0 && (
                <div className="flex flex-wrap items-center gap-2">
                  <label className="flex items-center gap-1.5 text-xs text-muted">
                    {t("ui.sortBy")}
                    <select
                      aria-label={t("ui.sortBy")}
                      className="rounded-control border border-line bg-surface px-1.5 py-1 text-xs text-ink"
                      value={sort?.key ?? ""}
                      onChange={(event) => {
                        const key = event.target.value;
                        setSort(key ? { key, direction: "asc" } : null);
                        setPage(0);
                      }}
                    >
                      <option value="">{t("ui.defaultOrder")}</option>
                      {sortableColumns.map((column) => (
                        <option key={column.key} value={column.key}>
                          {column.header}
                        </option>
                      ))}
                    </select>
                  </label>
                  {sort && (
                    <Button
                      variant="secondary"
                      aria-label={sort.direction === "asc" ? t("ui.sortDescending") : t("ui.sortAscending")}
                      onClick={() => setSort({ ...sort, direction: sort.direction === "asc" ? "desc" : "asc" })}
                    >
                      {sort.direction === "asc" ? (
                        <ArrowUp size={ICON.sm} aria-hidden="true" />
                      ) : (
                        <ArrowDown size={ICON.sm} aria-hidden="true" />
                      )}
                    </Button>
                  )}
                </div>
              )}
              <ul className="grid gap-2">
                {visible.map((row, index) => {
                  const key = rowKey(row);
                  const rowErrorText = rowError?.(row) ?? cellErrors[key];
                  return (
                    <li
                      key={key}
                      {...(onRowClick
                        ? {
                            role: "button",
                            tabIndex: 0,
                            onClick: (event: React.MouseEvent) => {
                              if ((event.target as HTMLElement).closest("button, a, input, select, textarea, summary")) {
                                return;
                              }
                              onRowClick(row);
                            },
                            onKeyDown: (event: React.KeyboardEvent) => {
                              if ((event.target as HTMLElement).closest("button, a, input, select, textarea, summary")) {
                                return;
                              }
                              if (event.key === "Enter" || event.key === " ") {
                                event.preventDefault();
                                onRowClick(row);
                              }
                            },
                          }
                        : {})}
                      className={cn(
                        "rounded-card border border-line bg-surface p-3 shadow-card transition-colors hover:border-brand/30",
                        onRowClick && "cursor-pointer",
                        index === activeRow && "border-brand/40 bg-brand-soft/30",
                      )}
                    >
                      <dl className="grid gap-1.5 text-sm">
                        {visibleColumns.map((column) => (
                          <div key={column.key} className="flex items-start justify-between gap-3">
                            <dt className="text-xs font-medium uppercase tracking-wide text-muted">{column.header}</dt>
                            <dd className="text-right">
                              {column.render ? column.render(row) : <CellValue value={rawValue(row, column)} />}
                            </dd>
                          </div>
                        ))}
                      </dl>
                      {rowErrorText && (
                        <p role="alert" className="mt-2 text-xs text-danger">
                          {rowErrorText}
                        </p>
                      )}
                      {renderExpanded && (
                        <div className="mt-2 border-t border-line/70 pt-2 text-sm">{renderExpanded(row)}</div>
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
            </>
          ) : (
            <div className="max-h-[70vh] overflow-auto rounded-card border border-line/70 bg-surface shadow-card">
              <table className="w-full border-collapse text-sm">
                {caption && <caption className="sr-only">{caption}</caption>}
                <colgroup>
                  {renderExpanded && <col style={{ width: 36 }} />}
                  {selectable && <col style={{ width: 40 }} />}
                  {visibleColumns.map((column) => (
                    <col key={column.key} style={widths[column.key] ? { width: widths[column.key] } : undefined} />
                  ))}
                </colgroup>
                <thead className="sticky top-0 z-10 border-b border-line bg-surface/95 backdrop-blur">
                  <tr className="text-left">
                    {renderExpanded && <th scope="col" className={cn(cellPadding, "w-8")} aria-hidden="true" />}
                    {selectable && (
                      <th
                        scope="col"
                        className={cn(cellPadding, "w-10", stickyFirstColumn && "sticky left-0 z-[9] bg-surface")}
                      >
                        <input
                          type="checkbox"
                          className="accent-brand"
                          aria-label={t("ui.selectAll")}
                          checked={allOnPageSelected}
                          onChange={togglePage}
                        />
                      </th>
                    )}
                    {visibleColumns.map((column, index) => (
                      <th
                        key={column.key}
                        scope="col"
                        className={cn(
                          cellPadding,
                          "relative",
                          stickyFirstColumn && index === 0 && cn("sticky z-[9] bg-surface", stickyOffset),
                        )}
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
                            title={
                              sort?.key !== column.key
                                ? t("ui.sortAscending")
                                : sort.direction === "asc"
                                  ? t("ui.sortDescending")
                                  : t("ui.clearSort")
                            }
                            className="group inline-flex items-center gap-1 transition-colors hover:text-ink"
                          >
                            {column.header}
                            {sort?.key === column.key ? (
                              sort.direction === "asc" ? (
                                <ArrowUp size={ICON.xs} aria-hidden="true" />
                              ) : (
                                <ArrowDown size={ICON.xs} aria-hidden="true" />
                              )
                            ) : (
                              <ArrowUp
                                size={ICON.xs}
                                aria-hidden="true"
                                className="opacity-30 transition-opacity group-hover:opacity-70"
                              />
                            )}
                          </button>
                        ) : (
                          column.header
                        )}
                        {/* Resize affordance: pointer-only, decorative. */}
                        <span
                          aria-hidden="true"
                          onMouseDown={(event) => startResize(column.key, event)}
                          className="absolute right-0 top-0 h-full w-1.5 cursor-col-resize rounded transition-colors hover:bg-brand/30 active:bg-brand/50"
                        />
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {groupedRows
                    ? groupedRows.map(([group, groupRows]) => (
                        <Fragment key={group}>
                          <tr className="border-b border-line/60 bg-canvas/60">
                            <td colSpan={columnCount} className="px-2 py-1.5">
                              <button
                                type="button"
                                aria-expanded={!collapsedGroups.has(group)}
                                onClick={() => toggleGroup(group)}
                                className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-muted transition-colors hover:text-ink"
                              >
                                <ChevronDown
                                  size={ICON.sm}
                                  aria-hidden="true"
                                  className={cn("transition-transform", collapsedGroups.has(group) && "-rotate-90")}
                                />
                                {group}
                                <span className="rounded-full bg-surface px-1.5 py-0.5 text-[10px] font-medium tabular-nums text-muted ring-1 ring-inset ring-line">
                                  {groupRows.length}
                                </span>
                              </button>
                            </td>
                          </tr>
                          {!collapsedGroups.has(group) && groupRows.map((row) => renderRow(row, visible.indexOf(row)))}
                        </Fragment>
                      ))
                    : visible.map((row, index) => renderRow(row, index))}
                </tbody>
              </table>
            </div>
          )}
          {paginated && (pageCount > 1 || (!paging && !minimal)) && (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span role="status" aria-live="polite" className="text-xs text-muted">
                {t("ui.showingRange", { from: rangeStart, to: rangeEnd, total: totalRows })}
              </span>
              <div className="flex items-center gap-2">
                {!paging && !minimal && (
                  <label className="flex items-center gap-1.5 text-xs text-muted">
                    {t("ui.rowsPerPage")}
                    <select
                      aria-label={t("ui.rowsPerPage")}
                      className="rounded-control border border-line bg-surface px-1.5 py-1 text-xs text-ink"
                      value={pageSizeState}
                      onChange={(event) => {
                        setPageSizeState(Number(event.target.value));
                        setPage(0);
                      }}
                    >
                      {[10, 25, 50, 100].map((size) => (
                        <option key={size} value={size}>
                          {size}
                        </option>
                      ))}
                    </select>
                  </label>
                )}
                <Button
                  variant="secondary"
                  className="px-3 text-xs"
                  disabled={currentPage === 0}
                  onClick={() => goToPage(currentPage - 1)}
                >
                  <ChevronLeft size={ICON.sm} aria-hidden="true" />
                  {t("ui.previous")}
                </Button>
                <label className="flex items-center gap-1 text-xs text-muted">
                  {t("ui.page")}
                  <input
                    key={currentPage}
                    type="number"
                    min={1}
                    max={pageCount}
                    defaultValue={currentPage + 1}
                    aria-label={t("ui.goToPage")}
                    className="h-8 w-14 rounded-control border border-line bg-surface px-1.5 text-center text-xs text-ink"
                    onKeyDown={(event) => {
                      if (event.key === "Enter") {
                        event.preventDefault();
                        jumpToPage(event.currentTarget);
                      }
                    }}
                    onBlur={(event) => jumpToPage(event.currentTarget)}
                  />
                  {t("ui.ofPages", { pages: pageCount })}
                </label>
                <Button
                  variant="secondary"
                  className="px-3 text-xs"
                  disabled={currentPage >= pageCount - 1}
                  onClick={() => goToPage(currentPage + 1)}
                >
                  {t("ui.next")}
                  <ChevronRight size={ICON.sm} aria-hidden="true" />
                </Button>
              </div>
            </div>
          )}
        </>
      )}

      {/* Printable view: the global print styles show only #print-section. */}
      {printing && (
        <PrintSection
          onClose={() => setPrinting(false)}
          title={caption ?? emptyTitle ?? "Report"}
          subtitle={t("ui.printedRows", { count: String(sorted.length) })}
          documentNumber={caption ?? undefined}
          meta={[
            { label: t("ui.rows"), value: String(sorted.length) },
            { label: t("ui.columns"), value: String(columns.length) },
          ]}
          footer={<span>System generated report</span>}
        >
          <div className="overflow-hidden rounded-xl border border-line">
            <table className="w-full border-collapse text-sm">
              <thead className="bg-canvas/60">
                <tr className="border-b border-line text-left">
                  {columns.map((column) => (
                    <th key={column.key} scope="col" className="px-4 py-3 text-[11px] font-semibold uppercase tracking-[0.08em] text-muted">
                      {column.header}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {sorted.map((row, index) => (
                  <tr key={rowKey(row)} className="border-b border-line/60">
                    {columns.map((column, colIndex) => (
                      <td key={column.key} className="px-4 py-2.5 text-ink">
                        {colIndex === 0 ? (
                          <span className="inline-flex items-center gap-2">
                            <span className="text-[10px] tabular-nums text-muted">{index + 1}.</span>
                            <span>{String(column.csv ? column.csv(row) : (rawValue(row, column) ?? "—"))}</span>
                          </span>
                        ) : (
                          String(column.csv ? column.csv(row) : (rawValue(row, column) ?? "—"))
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </PrintSection>
      )}

      <ConfirmDialog
        open={viewToDelete !== null}
        title={t("ui.deleteViewTitle", { name: viewToDelete ?? "" })}
        description={t("ui.deleteViewDescription")}
        confirmLabel={t("ui.delete")}
        confirmVariant="danger"
        onCancel={() => setViewToDelete(null)}
        onConfirm={() => {
          if (viewToDelete) {
            deleteView(viewToDelete);
          }
          setViewToDelete(null);
        }}
      />
    </div>
  );
}
