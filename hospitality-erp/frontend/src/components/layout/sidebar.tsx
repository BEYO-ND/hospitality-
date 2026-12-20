import type { LucideIcon } from "lucide-react";
import { Star } from "lucide-react";
import { cn } from "../../lib/utils";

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
}

interface Props {
  groups: NavGroup[];
  active: string;
  onSelect: (id: string) => void;
  pinnedIds?: string[];
  onTogglePin?: (id: string) => void;
  onPrefetch?: (id: string) => void;
}

export function filterNavGroups(groups: NavGroup[], granted: Set<string>): NavGroup[] {
  return groups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => !item.permissions || item.permissions.some((code) => granted.has(code))),
    }))
    .filter((group) => group.items.length > 0);
}

export function SidebarNav({ groups, active, onSelect, pinnedIds = [], onTogglePin, onPrefetch }: Props) {
  return (
    <nav className="grid gap-6">
      {groups.map((group) => (
        <div key={group.label}>
          <p className="mb-1.5 flex items-center gap-2 px-2.5 text-[11px] font-semibold uppercase tracking-[0.14em] text-white/75">
            <span aria-hidden="true" className="h-1 w-1 rounded-full bg-accent" />
            {group.label}
          </p>
          <ul className="grid gap-0.5">
            {group.items.map((item) => {
              const Icon = item.icon;
              const pinned = pinnedIds.includes(item.id);
              const isActive = active === item.id;
              return (
                <li key={item.id} className="group flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => onSelect(item.id)}
                    onMouseEnter={() => onPrefetch?.(item.id)}
                    onFocus={() => onPrefetch?.(item.id)}
                    aria-current={isActive ? "page" : undefined}
                    className={cn(
                      "relative flex flex-1 items-center gap-2.5 overflow-hidden rounded-control px-2.5 py-2 text-left text-sm transition-all duration-200 ease-out",
                      isActive
                        ? "bg-brand-soft font-semibold text-brand-strong shadow-[0_4px_14px_-6px_rgba(0,0,0,0.35)]"
                        : "text-white/90 hover:translate-x-0.5 hover:bg-white/10 hover:text-white",
                    )}
                  >
                    {/* Sliding active indicator */}
                    <span
                      aria-hidden="true"
                      className={cn(
                        "absolute left-0 top-1/2 w-1 -translate-y-1/2 rounded-r-full transition-all duration-300 ease-out",
                        isActive
                          ? "h-4 bg-accent opacity-100"
                          : "h-0 bg-white/50 opacity-0 group-hover:h-2 group-hover:opacity-100",
                      )}
                    />
                    {Icon && (
                      <Icon
                        size={16}
                        aria-hidden="true"
                        className={cn(
                          "shrink-0 transition-colors",
                          isActive ? "text-brand-strong" : "text-white/70 group-hover:text-white",
                        )}
                      />
                    )}
                    <span className="truncate">{item.label}</span>
                  </button>
                  {onTogglePin && (
                    <button
                      type="button"
                      aria-label={pinned ? `Unpin ${item.label}` : `Pin ${item.label}`}
                      aria-pressed={pinned}
                      onClick={() => onTogglePin(item.id)}
                      className={cn(
                        "rounded p-1.5 transition-all duration-200 hover:scale-110 hover:bg-white/10",
                        pinned
                          ? "text-accent"
                          : "text-white/50 opacity-0 focus-visible:opacity-100 group-hover:opacity-100",
                      )}
                    >
                      <Star size={13} fill={pinned ? "currentColor" : "none"} aria-hidden="true" />
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}
