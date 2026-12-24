import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BarChart3,
  BellRing,
  Building2,
  CalendarDays,
  Contact,
  CreditCard,
  KeyRound,
  Keyboard,
  Landmark,
  LayoutDashboard,
  Menu,
  Moon,
  Package,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  RefreshCw,
  ShieldCheck,
  Shirt,
  ShoppingCart,
  Sun,
  Utensils,
  Flame,
  Users,
  Wallet,
  X,
} from "lucide-react";
import { lazy, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { listMyTenants, listProperties, type LoginResponse } from "../api";
import { api } from "../api/client";
import type { PaletteAction } from "../components/layout/command-palette";
import { NotFound } from "../components/feedback/not-found";
import { PermissionDenied } from "../components/feedback/permission-denied";
import { BrandMark, BrandWordmark } from "../components/layout/brand";
import { RetryStatusBar } from "../components/feedback/retry-status-bar";
import { Breadcrumbs } from "../components/layout/breadcrumbs";
import { ErrorBoundary } from "../components/feedback/error-boundary";

const CommandPalette = lazy(() =>
  import("../components/layout/command-palette").then((m) => ({ default: m.CommandPalette })),
);
const AccountMenu = lazy(() => import("../components/layout/account-menu").then((m) => ({ default: m.AccountMenu })));
const NotificationInbox = lazy(() =>
  import("../components/layout/notification-inbox").then((m) => ({ default: m.NotificationInbox })),
);
const SessionExpiryDialog = lazy(() =>
  import("../components/layout/session-expiry-dialog").then((m) => ({ default: m.SessionExpiryDialog })),
);
const ShortcutsHelp = lazy(() =>
  import("../components/layout/shortcuts-help").then((m) => ({ default: m.ShortcutsHelp })),
);
import { filterNavGroups, SidebarNav, type NavGroup } from "../components/layout/sidebar";
import { PageSkeleton } from "../components/feedback/page-skeleton";
import { Button } from "../components/ui/button";
import { Tooltip } from "../components/ui/tooltip";
import { useThemeStore } from "../store/theme";
import { usePropertyStore } from "../store/property";
import { useNavigationStore } from "../store/navigation";
import { useSessionStore } from "../store/session";
import { ICON } from "../lib/icons";
import { decodeExp } from "../lib/jwt";
import { useHashRoute } from "../lib/use-hash-route";
import { useGlobalShortcuts } from "../lib/use-global-shortcuts";
import { usePullToRefresh } from "../lib/use-pull-to-refresh";
import { cn } from "../lib/utils";
import { t } from "../i18n/messages";
import { Combobox } from "../components/ui/combobox";
import { Badge } from "../components/ui/badge";
import { EmptyState } from "../components/feedback/empty-state";

interface Props {
  session: LoginResponse;
  onLogout: () => void;
}

const pageLoaders = {
  access: () => import("./Access"),
  frontdesk: () => import("./FrontDesk"),
  home: () => import("./Home"),
  notifications: () => import("./Notifications"),
  billing: () => import("./Billing"),
  finance: () => import("./Finance"),
  folio: () => import("./FolioDetail"),
  guests: () => import("./Guests"),
  housekeeping: () => import("./Housekeeping"),
  hr: () => import("./Hr"),
  inventory: () => import("./Inventory"),
  kitchen: () => import("./Kitchen"),
  laundry: () => import("./Laundry"),
  platform: () => import("./PlatformAdmin"),
  pos: () => import("./Pos"),
  procurement: () => import("./Procurement"),
  properties: () => import("./PropertyManagement"),
  reports: () => import("./Reports"),
  reservations: () => import("./Reservations"),
  restaurant: () => import("./Restaurant"),
} as const;

type LoaderId = keyof typeof pageLoaders;

const Access = lazy(() => pageLoaders.access().then((module) => ({ default: module.Access })));
const FrontDesk = lazy(() => pageLoaders.frontdesk().then((module) => ({ default: module.FrontDesk })));
const Home = lazy(() => pageLoaders.home().then((module) => ({ default: module.Home })));
const Notifications = lazy(() => pageLoaders.notifications().then((module) => ({ default: module.Notifications })));
const Billing = lazy(() => pageLoaders.billing().then((module) => ({ default: module.Billing })));
const Finance = lazy(() => pageLoaders.finance().then((module) => ({ default: module.Finance })));
const FolioDetailPage = lazy(() => pageLoaders.folio().then((module) => ({ default: module.FolioDetailPage })));
const Guests = lazy(() => pageLoaders.guests().then((module) => ({ default: module.Guests })));
const Housekeeping = lazy(() => pageLoaders.housekeeping().then((module) => ({ default: module.Housekeeping })));
const Hr = lazy(() => pageLoaders.hr().then((module) => ({ default: module.Hr })));
const Inventory = lazy(() => pageLoaders.inventory().then((module) => ({ default: module.Inventory })));
const Kitchen = lazy(() => pageLoaders.kitchen().then((module) => ({ default: module.Kitchen })));
const Laundry = lazy(() => pageLoaders.laundry().then((module) => ({ default: module.Laundry })));
const PlatformAdmin = lazy(() => pageLoaders.platform().then((module) => ({ default: module.PlatformAdmin })));
const Pos = lazy(() => pageLoaders.pos().then((module) => ({ default: module.Pos })));
const Procurement = lazy(() => pageLoaders.procurement().then((module) => ({ default: module.Procurement })));
const PropertyManagement = lazy(() =>
  pageLoaders.properties().then((module) => ({ default: module.PropertyManagement })),
);
const Reports = lazy(() => pageLoaders.reports().then((module) => ({ default: module.Reports })));
const Reservations = lazy(() => pageLoaders.reservations().then((module) => ({ default: module.Reservations })));
const Restaurant = lazy(() => pageLoaders.restaurant().then((module) => ({ default: module.Restaurant })));

const mobileTabs = [
  { id: "home", label: "Home", icon: LayoutDashboard },
  { id: "frontdesk", label: "Front Desk", icon: Building2 },
  { id: "reservations", label: "Bookings", icon: CalendarDays },
  { id: "restaurant", label: "Dining", icon: Utensils },
] as const;

/** Groups permission codes by their module prefix ("pms.reservation.read" -> "pms"). */
function permissionGroups(codes: string[]): [string, string[]][] {
  const byPrefix = new Map<string, string[]>();
  for (const code of [...codes].sort()) {
    const prefix = code.split(".")[0] ?? "other";
    byPrefix.set(prefix, [...(byPrefix.get(prefix) ?? []), code]);
  }
  return [...byPrefix.entries()];
}

const groups: NavGroup[] = [
  {
    label: "Overview",
    items: [{ id: "home", label: "Home", icon: LayoutDashboard }],
  },
  {
    label: "Front office",
    items: [
      { id: "frontdesk", label: "Front Desk", icon: Building2, permissions: ["pms.reservation.read"] },
      { id: "reservations", label: "Reservations", icon: CalendarDays, permissions: ["pms.reservation.read"] },
      { id: "guests", label: "Guests", icon: Contact, permissions: ["guests.profile.read"] },
      { id: "folio", label: "Folio", icon: Wallet, permissions: ["guests.folio.read"] },
      {
        id: "housekeeping",
        label: "Housekeeping",
        icon: Shirt,
        permissions: ["operations.housekeeping.read", "operations.room_status.read"],
      },
    ],
  },
  {
    label: "Sales",
    items: [
      { id: "pos", label: "POS", icon: ShoppingCart, permissions: ["pos.sale.create"] },
      { id: "restaurant", label: "Restaurant", icon: Utensils, permissions: ["restaurant.order.read"] },
      { id: "kitchen", label: "Kitchen", icon: Flame, permissions: ["restaurant.kitchen.update"] },
    ],
  },
  {
    label: "Stock",
    items: [
      {
        id: "inventory",
        label: "Inventory",
        icon: Package,
        permissions: ["inventory.balance.read", "inventory.movement.read"],
      },
      {
        id: "procurement",
        label: "Procurement",
        icon: ShoppingCart,
        permissions: ["procurement.request.read", "procurement.order.read"],
      },
      { id: "laundry", label: "Laundry", icon: Shirt, permissions: ["laundry.job.read"] },
    ],
  },
  {
    label: "Finance",
    items: [
      {
        id: "finance",
        label: "Finance",
        icon: Landmark,
        permissions: ["finance.journal.read", "finance.ap_invoice.read"],
      },
      {
        id: "billing",
        label: "Billing",
        icon: CreditCard,
        permissions: ["platform.subscription.read", "platform.billing.read"],
      },
    ],
  },
  {
    label: "People",
    items: [
      {
        id: "hr",
        label: "HR",
        icon: Users,
        permissions: ["hr.payroll.read", "hr.leave_type.read", "hr.shift.read", "hr.leave.request"],
      },
    ],
  },
  {
    label: "Administration",
    items: [
      {
        id: "properties",
        label: "Properties",
        icon: Building2,
        permissions: ["property.read", "organization.read"],
      },
      {
        id: "access",
        label: "Access",
        icon: ShieldCheck,
        permissions: ["identity.role.read", "identity.membership.read"],
      },
      {
        id: "notifications",
        label: "Notifications",
        icon: BellRing,
        permissions: ["notifications.template.read", "notifications.send"],
      },
      { id: "platform", label: "Platform Admin", icon: Building2, permissions: ["platform.admin"] },
      { id: "reports", label: "Reports", icon: BarChart3, permissions: ["reporting.read"] },
      { id: "permissions", label: "Permissions", icon: KeyRound, permissions: ["identity.permission.read"] },
    ],
  },
];

export function Dashboard({ session, onLogout }: Props) {
  const [view, navigate] = useHashRoute("home");
  useGlobalShortcuts();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const theme = useThemeStore((state) => state.theme);
  const toggleTheme = useThemeStore((state) => state.toggle);
  const recent = useNavigationStore((state) => state.recent);
  const pinned = useNavigationStore((state) => state.pinned);
  const visit = useNavigationStore((state) => state.visit);
  const togglePin = useNavigationStore((state) => state.togglePin);
  const reorderPinned = useNavigationStore((state) => state.reorderPinned);
  const movePinned = useNavigationStore((state) => state.movePinned);
  const propertyId = usePropertyStore((state) => state.propertyId);
  const setPropertyId = usePropertyStore((state) => state.setPropertyId);
  const properties = useQuery({
    queryKey: ["properties"],
    queryFn: () => listProperties(session.access_token),
  });
  const myTenants = useQuery({
    queryKey: ["my-tenants"],
    queryFn: () => listMyTenants(session.access_token),
  });
  const activeTenant = myTenants.data?.find((row) => row.tenant_id === session.tenant_id);
  const permissions = useQuery({
    queryKey: ["permissions"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/me/permissions", {
        headers: { Authorization: `Bearer ${session.access_token}` },
      });
      if (error) {
        throw new Error(JSON.stringify(error));
      }
      return data ?? [];
    },
  });
  const platformAdmin = useQuery({
    queryKey: ["platform-admin"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/platform/me", {
        headers: { Authorization: `Bearer ${session.access_token}` },
      });
      // Any failure (including 403 for non-admins) means no platform-admin access.
      return !error && Boolean(data?.is_platform_admin);
    },
    retry: false,
  });
  // Fail closed until both permission sources have settled.
  const accessDenied = permissions.isError;
  const accessLoaded = (permissions.data !== undefined || accessDenied) && platformAdmin.data !== undefined;
  const accessReady = accessLoaded && !accessDenied;
  const granted = useMemo(
    () => new Set([...(permissions.data ?? []), ...(platformAdmin.data ? ["platform.admin"] : [])]),
    [permissions.data, platformAdmin.data],
  );
  const visibleGroups = useMemo(() => (accessReady ? filterNavGroups(groups, granted) : []), [accessReady, granted]);

  const knownIds = useMemo(() => new Set(groups.flatMap((group) => group.items.map((item) => item.id))), []);
  const visibleIds = useMemo(
    () => new Set(visibleGroups.flatMap((group) => group.items.map((item) => item.id))),
    [visibleGroups],
  );
  const visibleTabs = mobileTabs.filter((tab) => visibleIds.has(tab.id));
  const isKnown = knownIds.has(view);
  const isAllowed = accessReady && visibleIds.has(view);

  useEffect(() => {
    if (!accessReady || window.location.hash || visibleIds.has(view)) {
      return;
    }
    navigate((visibleIds.values().next().value as string | undefined) ?? "home");
  }, [accessReady, view, navigate, visibleIds]);

  function select(id: string) {
    visit(id);
    navigate(id);
    setDrawerOpen(false);
  }

  const itemsById = new Map(groups.flatMap((group) => group.items).map((item) => [item.id, item]));
  const shortcutGroups: NavGroup[] = [
    {
      label: "Pinned",
      reorderable: true,
      items: pinned
        .map((id) => itemsById.get(id))
        .filter((item): item is NonNullable<typeof item> => !!item && visibleIds.has(item.id)),
    },
    {
      label: "Recent",
      items: recent
        .filter((id) => !pinned.includes(id))
        .map((id) => itemsById.get(id))
        .filter((item): item is NonNullable<typeof item> => !!item && visibleIds.has(item.id)),
    },
  ].filter((group) => group.items.length > 0);
  const displayGroups = [...shortcutGroups, ...visibleGroups];
  const activeGroup = groups.find((group) => group.items.some((item) => item.id === view));
  const activeLabel = activeGroup?.items.find((item) => item.id === view)?.label ?? "Page";
  const [announcement, setAnnouncement] = useState("");

  useEffect(() => {
    setAnnouncement(`${activeLabel} page loaded`);
  }, [activeLabel]);

  const queryClient = useQueryClient();
  const pull = usePullToRefresh(() => void queryClient.invalidateQueries());
  const swipeStart = useRef<{ x: number; y: number } | null>(null);

  function onTouchStart(event: React.TouchEvent) {
    const touch = event.touches[0];
    if (touch) {
      swipeStart.current = { x: touch.clientX, y: touch.clientY };
    }
  }

  function onTouchEnd(event: React.TouchEvent) {
    const start = swipeStart.current;
    swipeStart.current = null;
    const touch = event.changedTouches[0];
    if (!start || !touch) {
      return;
    }
    const dx = touch.clientX - start.x;
    const dy = Math.abs(touch.clientY - start.y);
    if (dy > 60) {
      return;
    }
    if (!drawerOpen && start.x < 30 && dx > 60) {
      setDrawerOpen(true);
    } else if (drawerOpen && dx < -60) {
      setDrawerOpen(false);
    }
  }

  useEffect(() => {
    document.title = `${activeLabel} · Hospitality Plus`;
  }, [activeLabel]);

  // Countdown prompt a minute before the access token expires.
  const expiresAt = useMemo(() => decodeExp(session.access_token), [session.access_token]);
  const setSession = useSessionStore((state) => state.setSession);

  const [collapsed, setCollapsed] = useState(() => localStorage.getItem("sidebar-collapsed") === "1");
  useEffect(() => {
    localStorage.setItem("sidebar-collapsed", collapsed ? "1" : "0");
  }, [collapsed]);
  const [recentPropertyIds, setRecentPropertyIds] = useState<string[]>(() => {
    try {
      return JSON.parse(localStorage.getItem("hospitality-recent-properties") ?? "[]") as string[];
    } catch {
      return [];
    }
  });
  const propertyOptions = useMemo(() => {
    const all = properties.data ?? [];
    const byId = new Map(all.map((property) => [property.id, property]));
    const recent = recentPropertyIds
      .map((id) => byId.get(id))
      .filter((property): property is NonNullable<typeof property> => !!property);
    const rest = all.filter((property) => !recentPropertyIds.includes(property.id));
    return [
      { value: "", label: "All properties" },
      ...[...recent, ...rest].map((property) => ({ value: property.id, label: `${property.code} - ${property.name}` })),
    ];
  }, [properties.data, recentPropertyIds]);
  function chooseProperty(id: string) {
    setPropertyId(id || null);
    if (id) {
      const next = [id, ...recentPropertyIds.filter((recent) => recent !== id)].slice(0, 5);
      setRecentPropertyIds(next);
      localStorage.setItem("hospitality-recent-properties", JSON.stringify(next));
    }
  }
  const quickCreate = [
    { id: "new-reservation", label: "New reservation", icon: CalendarDays, run: () => select("reservations") },
    { id: "new-order", label: "New restaurant order", icon: Utensils, run: () => select("restaurant") },
    { id: "new-invoice", label: "New AP invoice", icon: Landmark, run: () => select("finance") },
  ];
  const paletteActions: PaletteAction[] = [
    ...quickCreate,
    { id: "toggle-theme", label: "Toggle theme", icon: Moon, run: toggleTheme },
    {
      id: "shortcuts",
      label: "Keyboard shortcuts",
      icon: Keyboard,
      run: () => window.dispatchEvent(new KeyboardEvent("keydown", { key: "?" })),
    },
  ];

  return (
    <div className="flex min-h-screen" onTouchStart={onTouchStart} onTouchEnd={onTouchEnd}>
      {/* Route changes are announced to screen readers. */}
      <div aria-live="polite" role="status" className="sr-only">
        {announcement}
      </div>
      <div
        key={view}
        aria-hidden="true"
        className="fixed left-0 top-0 z-50 h-0.5 w-full origin-left bg-brand animate-[route-progress_400ms_ease-out] motion-reduce:hidden"
      />
      {pull > 0 && (
        <div
          aria-hidden="true"
          className="pointer-events-none fixed inset-x-0 top-2 z-50 flex justify-center lg:hidden"
          style={{ opacity: Math.min(1, pull / 70) }}
        >
          <span className="grid h-8 w-8 place-items-center rounded-full bg-surface shadow-card ring-1 ring-line">
            <RefreshCw
              size={14}
              className={pull >= 70 ? "text-brand-strong" : "text-muted"}
              style={{ transform: `rotate(${pull * 4}deg)` }}
            />
          </span>
        </div>
      )}

      {/* Desktop sidebar: full height, flush left */}
      <aside
        aria-label="Modules"
        className={cn(
          "on-deep sticky top-0 hidden h-screen shrink-0 flex-col overflow-hidden bg-deep py-5 text-paper transition-[width] duration-500 ease-spring lg:flex",
          collapsed ? "w-[4.5rem] px-2" : "w-64 px-3",
        )}
      >
        <div
          className={cn("mb-6 flex items-center gap-2.5", collapsed ? "flex-col justify-center gap-2 px-0" : "px-1")}
        >
          <BrandMark size="md" />
          {!collapsed && (
            <span className="min-w-0 flex-1">
              <BrandWordmark className="max-h-12 max-w-[180px]" />
              <span className="block text-[10px] uppercase tracking-[0.18em] text-white/60">ERP Suite</span>
            </span>
          )}
          <button
            type="button"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-expanded={!collapsed}
            onClick={() => setCollapsed((value) => !value)}
            className="grid h-7 w-7 shrink-0 place-items-center rounded-full text-white/60 transition-colors hover:bg-white/10 hover:text-white"
          >
            {collapsed ? (
              <PanelLeftOpen size={ICON.sm} aria-hidden="true" />
            ) : (
              <PanelLeftClose size={ICON.sm} aria-hidden="true" />
            )}
          </button>
        </div>
        <div id="sidebar-nav" className="min-h-0 flex-1 overflow-y-auto">
          <SidebarNav
            collapsed={collapsed}
            groups={displayGroups}
            active={view}
            onSelect={select}
            pinnedIds={pinned}
            onTogglePin={togglePin}
            onPrefetch={(id) => void pageLoaders[id as LoaderId]?.()}
            onReorderPinned={(from, to) => reorderPinned(from, to)}
            onMovePinned={(id, direction) => movePinned(id, direction)}
          />
        </div>
        {!collapsed && (
          <div className="mt-4 shrink-0 space-y-1 px-2.5 text-[11px] leading-relaxed text-white/70">
            <p className="flex items-center gap-1.5">
              <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-accent" />
              <span className="truncate">{activeTenant?.tenant_name ?? t("shell.workspace")}</span>
            </p>
            {activeTenant?.tenant_code && <p className="pl-3">{activeTenant.tenant_code}</p>}
          </div>
        )}
      </aside>

      {/* Mobile drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-30 flex lg:hidden">
          <button
            type="button"
            aria-label="Close menu"
            className="absolute inset-0 bg-ink/40 backdrop-blur-sm animate-fade-in"
            onClick={() => setDrawerOpen(false)}
          />
          <aside
            aria-label="Menu"
            className="on-deep relative z-10 h-full w-72 max-w-[calc(100vw-2rem)] animate-[slide-in-left_250ms_ease-out] overflow-y-auto bg-deep p-4 text-paper shadow-overlay"
          >
            <div className="mb-4 flex items-center justify-between">
              <BrandMark size="lg" />
              <Button
                variant="ghost"
                className="text-white hover:bg-surface/10"
                aria-label="Close menu"
                onClick={() => setDrawerOpen(false)}
              >
                <X size={ICON.md} />
              </Button>
            </div>
            <SidebarNav
              groups={displayGroups}
              active={view}
              onSelect={select}
              pinnedIds={pinned}
              onTogglePin={togglePin}
              onPrefetch={(id) => void pageLoaders[id as LoaderId]?.()}
              onReorderPinned={(from, to) => reorderPinned(from, to)}
              onMovePinned={(id, direction) => movePinned(id, direction)}
            />
          </aside>
        </div>
      )}

      {/* Main column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex flex-col items-stretch gap-2 border-b border-line bg-surface/90 px-3 py-2.5 backdrop-blur sm:flex-row sm:items-center sm:gap-3 sm:px-6">
          <div className="flex min-w-0 items-center gap-2 sm:flex-1 sm:gap-3">
            <Button
              variant="ghost"
              className="shrink-0 lg:hidden"
              aria-label="Open menu"
              onClick={() => setDrawerOpen(true)}
            >
              <Menu size={ICON.lg} />
            </Button>
            <div className="min-w-0 flex-1">
              <Breadcrumbs group={activeGroup?.label} label={activeLabel} onHome={() => select("home")} />
            </div>
            <div className="flex shrink-0 items-center gap-1 sm:gap-2">
              <div className="hidden w-56 md:block">
                <label htmlFor="property-switcher" className="sr-only">
                  Active property
                </label>
                <Combobox
                  id="property-switcher"
                  options={propertyOptions}
                  value={propertyId ?? ""}
                  onChange={chooseProperty}
                  placeholder={t("shell.dashboard")}
                />
              </div>
              <details className="relative">
                <summary
                  aria-label="Quick create"
                  className="flex h-11 w-11 cursor-pointer list-none items-center justify-center gap-1.5 rounded-full bg-brand-strong text-sm font-semibold text-white transition-all hover:brightness-90 sm:h-auto sm:w-auto sm:justify-start sm:px-4 sm:py-2 [&::-webkit-details-marker]:hidden"
                >
                  <Plus size={ICON.sm} aria-hidden="true" />
                  <span className="hidden sm:inline">New</span>
                </summary>
                <div className="absolute right-0 z-20 mt-2 w-56 animate-fade-in rounded-card border border-line bg-surface p-1.5 shadow-overlay">
                  {quickCreate.map((action) => {
                    const Icon = action.icon;
                    return (
                      <button
                        key={action.id}
                        type="button"
                        onClick={(event) => {
                          action.run();
                          event.currentTarget.closest("details")?.removeAttribute("open");
                        }}
                        className="flex w-full items-center gap-2 rounded-control px-2.5 py-2 text-left text-sm transition-colors hover:bg-brand-soft/50"
                      >
                        <Icon size={ICON.sm} aria-hidden="true" className="text-muted" />
                        {action.label}
                      </button>
                    );
                  })}
                </div>
              </details>
              {visibleIds.has("notifications") && (
                <Suspense fallback={null}>
                  <NotificationInbox token={session.access_token} onViewAll={() => select("notifications")} />
                </Suspense>
              )}
              <Tooltip label={theme === "dark" ? t("shell.theme.light") : t("shell.theme.dark")}>
                <Button variant="secondary" aria-label="Toggle theme" onClick={toggleTheme}>
                  {theme === "dark" ? <Sun size={ICON.md} /> : <Moon size={ICON.md} />}
                </Button>
              </Tooltip>
              <Suspense fallback={null}>
                <AccountMenu tenantId={session.tenant_id} token={session.access_token} onLogout={onLogout} />
              </Suspense>
            </div>
          </div>
          <div className="w-full md:hidden">
            <label htmlFor="property-switcher-mobile" className="sr-only">
              Active property
            </label>
            <Combobox
              id="property-switcher-mobile"
              options={propertyOptions}
              value={propertyId ?? ""}
              onChange={chooseProperty}
              placeholder={t("shell.dashboard")}
            />
          </div>
        </header>

        <main id="main-content" className="min-w-0 flex-1 px-3 pb-24 pt-3 text-ink sm:px-6 sm:pt-5 lg:px-8 lg:pb-5">
          <div className="min-h-full rounded-card border border-line bg-surface p-3 shadow-card sm:p-5 lg:p-7">
            <Suspense fallback={<PageSkeleton />}>
              <ErrorBoundary key={view}>
                <div className="animate-fade-up motion-reduce:animate-none">
                  {!accessLoaded && <PageSkeleton />}
                  {accessLoaded && accessDenied && (
                    <PermissionDenied onHome={() => select("home")} onRetry={() => void permissions.refetch()} />
                  )}
                  {accessLoaded && !accessDenied && !isKnown && <NotFound onHome={() => select("home")} />}
                  {accessLoaded && !accessDenied && isKnown && !isAllowed && (
                    <PermissionDenied onHome={() => select("home")} />
                  )}
                  {accessLoaded && !accessDenied && isKnown && isAllowed && (
                    <>
                      {view === "home" && <Home token={session.access_token} onNavigate={select} />}
                      {view === "frontdesk" && <FrontDesk token={session.access_token} onNavigate={select} />}
                      {view === "notifications" && <Notifications token={session.access_token} />}
                      {view === "reservations" && (
                        <Reservations token={session.access_token} defaultPropertyId={propertyId ?? undefined} />
                      )}
                      {view === "guests" && <Guests token={session.access_token} />}
                      {view === "folio" && <FolioDetailPage token={session.access_token} />}
                      {view === "restaurant" && <Restaurant token={session.access_token} />}
                      {view === "pos" && <Pos token={session.access_token} />}
                      {view === "kitchen" && <Kitchen token={session.access_token} />}
                      {view === "inventory" && <Inventory token={session.access_token} />}
                      {view === "procurement" && <Procurement token={session.access_token} />}
                      {view === "hr" && <Hr token={session.access_token} />}
                      {view === "billing" && <Billing token={session.access_token} />}
                      {view === "housekeeping" && <Housekeeping token={session.access_token} />}
                      {view === "laundry" && <Laundry token={session.access_token} />}
                      {view === "properties" && <PropertyManagement token={session.access_token} />}
                      {view === "finance" && <Finance token={session.access_token} />}
                      {view === "platform" && <PlatformAdmin token={session.access_token} />}
                      {view === "access" && <Access token={session.access_token} />}
                      {view === "reports" && <Reports token={session.access_token} />}
                      {view === "permissions" && (
                        <section className="grid gap-4">
                          <h2 className="text-lg font-semibold">{t("permissions.title")}</h2>
                          {(permissions.data ?? []).length === 0 ? (
                            <EmptyState title={t("permissions.empty")} description={t("permissions.emptyDesc")} />
                          ) : (
                            <div className="grid gap-3">
                              {permissionGroups(permissions.data ?? []).map(([prefix, codes]) => (
                                <div key={prefix} className="rounded-card border border-line p-4">
                                  <p className="mb-2.5 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-muted">
                                    {prefix}
                                    <span className="rounded-full bg-canvas px-1.5 py-0.5 text-[10px] tabular-nums">
                                      {codes.length}
                                    </span>
                                  </p>
                                  <ul className="flex flex-wrap gap-1.5">
                                    {codes.map((code) => (
                                      <li key={code}>
                                        <Badge className="font-mono font-normal">{code}</Badge>
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              ))}
                            </div>
                          )}
                        </section>
                      )}
                    </>
                  )}
                </div>
              </ErrorBoundary>
            </Suspense>
          </div>
        </main>
      </div>

      {/* Mobile bottom tab bar */}
      <nav
        aria-label="Primary"
        className="fixed inset-x-0 bottom-0 z-20 border-t border-line bg-surface/95 pb-[env(safe-area-inset-bottom)] backdrop-blur lg:hidden"
      >
        <ul
          className="grid"
          style={{ gridTemplateColumns: `repeat(${Math.max(visibleTabs.length, 1)}, minmax(0, 1fr))` }}
        >
          {visibleTabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = view === tab.id;
            return (
              <li key={tab.id}>
                <a
                  href={`#${tab.id}`}
                  aria-current={isActive ? "page" : undefined}
                  onClick={() => visit(tab.id)}
                  className={cn(
                    "relative flex min-h-12 flex-col items-center justify-center gap-0.5 py-2 text-[10px] font-medium transition-colors",
                    isActive ? "text-brand-strong" : "text-muted hover:text-ink",
                  )}
                >
                  {isActive && <span aria-hidden="true" className="absolute top-0 h-0.5 w-8 rounded-full bg-brand" />}
                  <Icon size={20} aria-hidden="true" />
                  {tab.label}
                </a>
              </li>
            );
          })}
        </ul>
      </nav>

      <RetryStatusBar />
      <Suspense fallback={null}>
        <SessionExpiryDialog expiresAt={expiresAt} session={session} onRefreshed={setSession} onSignOut={onLogout} />
        <CommandPalette
          groups={visibleGroups}
          onSelect={select}
          actions={paletteActions}
          token={session.access_token}
        />
        <ShortcutsHelp />
      </Suspense>
    </div>
  );
}
