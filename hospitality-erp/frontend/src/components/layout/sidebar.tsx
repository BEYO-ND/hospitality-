import type { LucideIcon } from "lucide-react";
import { Search, Star } from "lucide-react";
import { useState } from "react";
import { ICON } from "../../lib/icons";
import { cn } from "../../lib/utils";
import { t } from "../../i18n/messages";

export interface NavItem {
  id: string;
  label: string;
  icon?: LucideIcon;
  /** Any one of these permission codes makes the item visible. Empty = always visible. */
  permissions?: string[];
}

export interface NavGroup {
  label: string;
  items: NavItem[];
  /** Pinned-style groups can be reordered by dragging or Alt+arrows. */
  reorderable?: boolean;
}

interface Props {
  groups: NavGroup[];
  active: string;
  onSelect: (id: string) => void;
  pinnedIds?: string[];
  onTogglePin?: (id: string) => void;
  onPrefetch?: (id: string) => void;
  /** Icon-only rail mode. Labels stay available to screen readers. */
  collapsed?: boolean;
  onReorderPinned?: (fromId: string, toId: string) => void;
  onMovePinned?: (id: string, direction: -1 | 1) => void;
}

export function filterNavGroups(groups: NavGroup[], granted: Set<string>): NavGroup[] {
  return groups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => !item.permissions || item.permissions.some((code) => granted.has(code))),
    }))
    .filter((group) => group.items.length > 0);
}

export function SidebarNav({
  groups,
  active,
  onSelect,
  pinnedIds = [],
  onTogglePin,
  onPrefetch,
  collapsed = false,
  onReorderPinned,
  onMovePinned,
}: Props) {
  const [query, setQuery] = useState("");
  const [draggingId, setDraggingId] = useState<string | null>(null);
  const [dragOverId, setDragOverId] = useState<string | null>(null);
  const synonyms: Record<string, string[]> = {
    reservations: ["booking", "bookings", "reservation"],
    frontdesk: ["front desk", "arrival", "arrivals", "departure", "departures", "check in", "check-in", "check out", "check-out"],
    guests: ["guest", "profiles", "customer", "customers"],
    folio: ["bill", "billing", "invoice", "payment", "ledger"],
    housekeeping: ["cleaning", "rooms", "housekeeping"],
    pos: ["point of sale", "cashier", "register", "sale"],
    restaurant: ["dining", "orders", "food", "menu"],
    kitchen: ["kds", "tickets", "cooking"],
    inventory: ["stock", "items", "warehouse"],
    procurement: ["purchase", "purchasing", "supplier", "suppliers", "po"],
    laundry: ["linen", "washing"],
    finance: ["accounting", "journal", "ap", "payments"],
    billing: ["subscription", "saas", "plan"],
    hr: ["payroll", "employees", "leave", "shifts"],
    properties: ["property", "buildings", "units", "rooms"],
    access: ["users", "roles", "permissions", "security"],
    notifications: ["messages", "alerts", "templates"],
    platform: ["admin", "tenants", "platform"],
    reports: ["analytics", "reporting", "stats"],
    permissions: ["rights", "access control"],
    home: ["dashboard", "overview"],
  };
  const needle = query.trim().toLowerCase();
  const visibleGroups = needle
    ? groups
        .map((group) => ({
          ...group,
          items: group.items.filter((item) => {
            const hay = `${item.label} ${(synonyms[item.id] ?? []).join(" ")}`.toLowerCase();
            return hay.includes(needle);
          }),
        }))
        .filter((group) => group.items.length > 0)
    : groups;

  return (
    <nav aria-label={t("shell.modules")} className="min-h-0">
      {!collapsed && (
        <div className="relative mb-4">
          <Search
            size={ICON.sm}
            aria-hidden="true"
            className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-white/50"
          />
          <input
            type="search"
            aria-label={t("shell.filterModules")}
            placeholder={t("shell.filterModules")}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            className="w-full rounded-full border border-white/15 bg-white/10 py-1.5 pl-8 pr-3 text-xs text-white outline-none transition-all duration-200 placeholder:text-white/50 focus:border-white/40 focus:bg-white/15 focus:ring-2 focus:ring-white/20 [&::-webkit-search-cancel-button]:hidden"
          />
        </div>
      )}

      <div className={cn("grid", collapsed ? "gap-2" : "gap-6")}>
        {visibleGroups.map((group, groupIndex) => (
          <div key={group.label} className={cn(collapsed && groupIndex > 0 && "border-t border-white/15 pt-2")}>
            <p
              className={cn(
                "mb-1.5 flex items-center gap-2 px-2.5 text-[11px] font-semibold uppercase tracking-[0.14em] text-white/75",
                collapsed && "sr-only",
              )}
            >
              <span aria-hidden="true" className="h-1 w-1 rounded-full bg-accent" />
              {group.label}
            </p>
            <ul className={cn("grid gap-0.5", collapsed && "justify-items-center")}>
              {group.items.map((item) => {
                const Icon = item.icon;
                const pinned = pinnedIds.includes(item.id);
                const isActive = active === item.id;
                return (
                  <li
                    key={item.id}
                    draggable={group.reorderable}
                    onDragStart={(event) => {
                      if (!group.reorderable) {
                        return;
                      }
                      setDraggingId(item.id);
                      event.dataTransfer.setData("text/plain", item.id);
                      event.dataTransfer.effectAllowed = "move";
                    }}
                    onDragOver={(event) => {
                      if (!group.reorderable || !onReorderPinned) {
                        return;
                      }
                      event.preventDefault();
                      event.dataTransfer.dropEffect = "move";
                      setDragOverId(item.id);
                    }}
                    onDragLeave={() => setDragOverId(null)}
                    onDrop={(event) => {
                      event.preventDefault();
                      const fromId = event.dataTransfer.getData("text/plain");
                      if (fromId && fromId !== item.id) {
                        onReorderPinned?.(fromId, item.id);
                      }
                      setDraggingId(null);
                      setDragOverId(null);
                    }}
                    onDragEnd={() => {
                      setDraggingId(null);
                      setDragOverId(null);
                    }}
                    title={group.reorderable ? "Drag to reorder · Alt+↑/↓" : undefined}
                    className={cn(
                      "group flex w-full items-center gap-1",
                      group.reorderable && "cursor-grab active:cursor-grabbing",
                      draggingId === item.id && "opacity-40",
                      dragOverId === item.id && draggingId !== item.id && "rounded-full ring-2 ring-accent/70",
                    )}
                  >
                    <button
                      type="button"
                      onClick={() => onSelect(item.id)}
                      onMouseEnter={() => onPrefetch?.(item.id)}
                      onFocus={() => onPrefetch?.(item.id)}
                      onKeyDown={(event) => {
                        if (!group.reorderable || !event.altKey) {
                          return;
                        }
                        if (event.key === "ArrowUp") {
                          event.preventDefault();
                          onMovePinned?.(item.id, -1);
                        } else if (event.key === "ArrowDown") {
                          event.preventDefault();
                          onMovePinned?.(item.id, 1);
                        }
                      }}
                      aria-current={isActive ? "page" : undefined}
                      title={collapsed ? item.label : undefined}
                      className={cn(
                        "relative flex flex-1 items-center gap-2.5 overflow-hidden rounded-full text-left text-sm transition-all duration-200 ease-out",
                        collapsed ? "justify-center px-0 py-2.5" : "px-3.5 py-2",
                        isActive
                          ? "font-semibold text-brand-strong shadow-[0_4px_14px_-6px_rgba(0,0,0,0.35)]"
                          : "text-white/90 hover:translate-x-0.5 hover:bg-white/10 hover:text-white",
                      )}
                    >
                      {isActive && <span aria-hidden="true" className="nav-liquid-indicator absolute inset-0 bg-brand-soft" />}
                      {Icon && (
                        <Icon
                          size={collapsed ? ICON.lg : ICON.md}
                          aria-hidden="true"
                          className={cn(
                            "relative shrink-0 transition-colors",
                            isActive ? "text-brand-strong" : "text-white/70 group-hover:text-white",
                          )}
                        />
                      )}
                      <span className={cn("relative truncate", collapsed && "sr-only")}>{item.label}</span>
                      {isActive && !collapsed && (
                        <span aria-hidden="true" className="relative ml-auto h-1.5 w-1.5 rounded-full bg-accent" />
                      )}
                    </button>
                    {onTogglePin && !collapsed && (
                      <button
                        type="button"
                        aria-label={pinned ? `Unpin ${item.label}` : `Pin ${item.label}`}
                        aria-pressed={pinned}
                        onClick={() => onTogglePin(item.id)}
                        className={cn(
                          "rounded p-1.5 transition-all duration-200 hover:scale-110 hover:bg-white/10 active:scale-75",
                          pinned
                            ? "animate-[pin-pop_300ms_ease-out] text-accent motion-reduce:animate-none"
                            : "text-white/50 opacity-0 focus-visible:opacity-100 group-hover:opacity-100",
                        )}
                      >
                        <Star size={ICON.sm} fill={pinned ? "currentColor" : "none"} aria-hidden="true" />
                      </button>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
        {visibleGroups.length === 0 && (
          <p className="px-2.5 py-4 text-center text-xs text-white/60">{t("shell.noModules", { query })}</p>
        )}
      </div>
    </nav>
  );
}
