import type { LucideIcon } from "lucide-react";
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
}

export function filterNavGroups(groups: NavGroup[], granted: Set<string>): NavGroup[] {
  return groups
    .map((group) => ({
      ...group,
      items: group.items.filter(
        (item) => !item.permissions || item.permissions.some((code) => granted.has(code)),
      ),
    }))
    .filter((group) => group.items.length > 0);
}

export function SidebarNav({ groups, active, onSelect }: Props) {
  return (
    <nav className="grid gap-6">
      {groups.map((group) => (
        <div key={group.label}>
          <p className="mb-1 px-2 text-xs font-semibold uppercase tracking-wide text-muted">{group.label}</p>
          <ul className="grid gap-1">
            {group.items.map((item) => {
              const Icon = item.icon;
              return (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => onSelect(item.id)}
                    aria-current={active === item.id ? "page" : undefined}
                    className={cn(
                      "flex w-full items-center gap-2 rounded-control px-2 py-1.5 text-left text-sm transition-colors",
                      active === item.id
                        ? "bg-brand-soft font-medium text-brand-strong"
                        : "text-ink hover:bg-canvas",
                    )}
                  >
                    {Icon && <Icon size={16} aria-hidden="true" />}
                    {item.label}
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}
