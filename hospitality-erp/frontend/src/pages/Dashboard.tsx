import { useIsFetching, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BarChart3,
  BellRing,
  PlugZap,
  Building2,
  CalendarDays,
  Contact,
  CreditCard,
  KeyRound,
  Keyboard,
  Landmark,
  LayoutDashboard,
  MapPinned,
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
  Globe,
  Users,
  Wallet,
  X,
} from "lucide-react";
import { lazy, Suspense, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { listMyTenants, listProperties, type LoginResponse } from "../api";
import { api } from "../api/client";
import type { PaletteAction } from "../components/layout/command-palette";
import { NotFound } from "../components/feedback/not-found";
import { PermissionDenied } from "../components/feedback/permission-denied";
import { BrandMark } from "../components/layout/brand";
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
import { formatTime } from "../lib/format";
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
  calendar: () => import("./Calendar"),
  frontdesk: () => import("./FrontDesk"),
  roomplanner: () => import("./RoomPlanner"),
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
  integrations: () => import("./Integrations"),
  reservations: () => import("./Reservations"),
  restaurant: () => import("./Restaurant"),
} as const;

type LoaderId = keyof typeof pageLoaders;

const Access = lazy(() => pageLoaders.access().then((module) => ({ default: module.Access })));
const Calendar = lazy(() => pageLoaders.calendar().then((module) => ({ default: module.Calendar })));
const FrontDesk = lazy(() => pageLoaders.frontdesk().then((module) => ({ default: module.FrontDesk })));
const RoomPlanner = lazy(() => pageLoaders.roomplanner().then((module) => ({ default: module.RoomPlanner })));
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
const Integrations = lazy(() => pageLoaders.integrations().then((module) => ({ default: module.Integrations })));
const Reservations = lazy(() => pageLoaders.reservations().then((module) => ({ default: module.Reservations })));
const Restaurant = lazy(() => pageLoaders.restaurant().then((module) => ({ default: module.Restaurant })));

const mobileTabs = [
  { id: "home", label: "Home", icon: LayoutDashboard },
  { id: "frontdesk", label: "Front Desk", icon: Building2 },
  { id: "reservations", label: "Bookings", icon: CalendarDays },
  { id: "restaurant", label: "Restaurant", icon: Utensils },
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
      { id: "roomplanner", label: "Room Planner", icon: MapPinned, permissions: ["pms.reservation.read"] },
      { id: "calendar", label: "Calendar", icon: CalendarDays, permissions: ["pms.reservation.read"] },
      { id: "reservations", label: "Bookings", icon: CalendarDays, permissions: ["pms.reservation.read"] },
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
        label: "Users & Access",
        icon: ShieldCheck,
        permissions: ["identity.role.read", "identity.membership.read"],
      },
      {
        id: "notifications",
        label: "Notifications",
        icon: BellRing,
        permissions: ["notifications.template.read", "notifications.send"],
      },
      {
        id: "integrations",
        label: "Integrations",
        icon: PlugZap,
        permissions: ["integrations.website_connection.read", "integrations.connection.read"],
      },
      { id: "platform", label: "Platform Admin", icon: Building2, permissions: ["platform.admin"] },
      { id: "reports", label: "Reports", icon: BarChart3, permissions: ["reporting.read"] },
      { id: "permissions", label: "Permissions (Admin)", icon: KeyRound, permissions: ["identity.permission.read"] },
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
    staleTime: 60_000,
  });
  const myTenants = useQuery({
    queryKey: ["my-tenants"],
    queryFn: () => listMyTenants(session.access_token),
    staleTime: 60_000,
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
    staleTime: 60_000,
  });
  const platformAdmin = useQuery({
    queryKey: ["platform-admin"],
    staleTime: 60_000,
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
  const tabsListRef = useRef<HTMLUListElement>(null);
  const tabRefs = useRef<Record<string, HTMLLIElement | null>>({});
  const [tabIndicator, setTabIndicator] = useState({ left: 0, width: 0, top: 0, height: 0, visible: false });

  useLayoutEffect(() => {
    const list = tabsListRef.current;
    const activeEl = tabRefs.current[view];
    if (!list || !activeEl) {
      setTabIndicator((prev) => (prev.visible ? { ...prev, visible: false } : prev));
      return;
    }
    const listRect = list.getBoundingClientRect();
    const rect = activeEl.getBoundingClientRect();
    const next = {
      left: rect.left - listRect.left,
      width: rect.width,
      top: rect.top - listRect.top,
      height: rect.height,
      visible: true,
    };
    setTabIndicator((prev) =>
      prev.visible && prev.left === next.left && prev.width === next.width && prev.top === next.top && prev.height === next.height
        ? prev
        : next,
    );
  }, [view, visibleTabs.length]);

  useEffect(() => {
    const list = tabsListRef.current;
    if (!list) return;
    const measure = () => {
      const activeEl = tabRefs.current[view];
      if (!tabsListRef.current || !activeEl) return;
      const listRect = tabsListRef.current.getBoundingClientRect();
      const rect = activeEl.getBoundingClientRect();
      const next = {
        left: rect.left - listRect.left,
        width: rect.width,
        top: rect.top - listRect.top,
        height: rect.height,
        visible: true,
      };
      setTabIndicator((prev) =>
        prev.visible && prev.left === next.left && prev.width === next.width && prev.top === next.top && prev.height === next.height
          ? prev
          : next,
      );
    };
    if (typeof ResizeObserver !== "undefined") {
      const ro = new ResizeObserver(measure);
      ro.observe(list);
      window.addEventListener("resize", measure);
      return () => {
        ro.disconnect();
        window.removeEventListener("resize", measure);
      };
    }
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [view, visibleTabs.length]);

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
  const fetching = useIsFetching();
  const [lastSyncedAt, setLastSyncedAt] = useState<Date | null>(null);
  useEffect(() => {
    if (fetching === 0) setLastSyncedAt(new Date());
  }, [fetching]);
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
      { value: "", label: t("shell.allProperties") },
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
    { id: "new-reservation", label: t("shell.action.newReservation"), icon: CalendarDays, run: () => select("reservations") },
    { id: "new-guest", label: "New guest", icon: Contact, run: () => select("guests") },
    { id: "new-order", label: t("shell.action.newOrder"), icon: Utensils, run: () => select("restaurant") },
    { id: "new-invoice", label: t("shell.action.newInvoice"), icon: Landmark, run: () => select("finance") },
    { id: "website-requests", label: "Website requests", icon: Globe, run: () => { window.location.hash = "reservations?tab=website-requests"; } },
    { id: "integrations", label: "Website integrations", icon: PlugZap, run: () => select("integrations") },
  ];
  const paletteActions: PaletteAction[] = [
    ...quickCreate,
    { id: "toggle-theme", label: t("shell.action.toggleTheme"), icon: Moon, run: toggleTheme },
    {
      id: "shortcuts",
      label: t("shell.action.shortcuts"),
      icon: Keyboard,
      run: () => window.dispatchEvent(new KeyboardEvent("keydown", { key: "?" })),
    },
  ];

  return (
    <div className="flex min-h-screen bg-canvas" onTouchStart={onTouchStart} onTouchEnd={onTouchEnd}>
      {/* Route changes are announced to screen readers. */}
      <div aria-live="polite" role="status" className="sr-only">
        {announcement}
      </div>
      <div
        key={view}
        aria-hidden="true"
        className="fixed left-0 top-0 z-50 h-[3px] w-full origin-left bg-gradient-to-r from-brand via-accent to-brand shadow-[0_0_16px_rgb(var(--color-brand)/0.45)] animate-[route-progress_520ms_cubic-bezier(0.22,1,0.36,1)] motion-reduce:hidden"
      />
      {pull > 0 && (
        <div
          aria-hidden="true"
          className="pointer-events-none fixed inset-x-0 top-2 z-50 flex justify-center lg:hidden"
          style={{ opacity: Math.min(1, pull / 70), transform: `translateY(${Math.min(pull * 0.15, 10)}px)` }}
        >
          <span className="grid h-9 w-9 place-items-center rounded-full bg-surface/95 shadow-card ring-1 ring-line backdrop-blur">
            <RefreshCw
              size={15}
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
          "on-deep sticky top-0 hidden h-screen shrink-0 flex-col overflow-hidden border-r border-white/5 bg-deep py-5 text-paper shadow-rail transition-[width] duration-500 ease-spring lg:flex",
          collapsed ? "w-[4.75rem] px-2" : "w-[17rem] px-3",
        )}
      >
        <div aria-hidden="true" className="pointer-events-none absolute inset-0">
          <div className="absolute -top-20 left-0 h-48 w-48 rounded-full bg-brand/15 blur-3xl" />
          <div className="absolute bottom-10 -right-10 h-40 w-40 rounded-full bg-accent/10 blur-3xl" />
        </div>
        <div
          className={cn("relative mb-6 flex items-center gap-2.5", collapsed ? "flex-col justify-center gap-2 px-0" : "px-1")}
        >
          <BrandMark size="md" className="rounded-xl bg-white/5 p-1 ring-1 ring-white/10" />
          {!collapsed && (
            <span className="min-w-0 flex-1">
              <span className="block truncate font-display text-base font-semibold text-white">Hospitality Plus</span>
              <span className="mt-0.5 block text-xs uppercase tracking-[0.2em] text-white/65">ERP Suite</span>
            </span>
          )}
          <button
            type="button"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-expanded={!collapsed}
            onClick={() => setCollapsed((value) => !value)}
            className="grid h-11 w-11 shrink-0 place-items-center rounded-full border border-white/15 bg-white/5 text-white/80 transition-all hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
          >
            {collapsed ? (
              <PanelLeftOpen size={ICON.sm} aria-hidden="true" />
            ) : (
              <PanelLeftClose size={ICON.sm} aria-hidden="true" />
            )}
          </button>
        </div>
        <div id="sidebar-nav" className="relative min-h-0 flex-1 overflow-y-auto">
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
            loading={!accessLoaded}
          />
        </div>
        {!collapsed && (
          <div className="relative mt-4 shrink-0 rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-3 text-xs leading-relaxed text-white/70">
            <p className="flex items-center gap-2">
              <span aria-hidden="true" className="h-2 w-2 rounded-full bg-accent shadow-[0_0_0_4px_rgb(var(--color-accent)/0.12)]" />
              <span className="truncate font-medium text-white/85">{activeTenant?.tenant_name ?? t("shell.workspace")}</span>
            </p>
            {activeTenant?.tenant_code && <p className="mt-1 pl-4 text-white/55">{activeTenant.tenant_code}</p>}
          </div>
        )}
      </aside>

      {/* Mobile drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <button
            type="button"
            aria-label={t("shell.closeMenu")}
            className="absolute inset-0 bg-ink/45 backdrop-blur-[3px] animate-fade-in"
            onClick={() => setDrawerOpen(false)}
          />
          <aside
            aria-label={t("shell.navigation")}
            className="on-deep relative z-10 h-full w-[min(20rem,calc(100vw-1.25rem))] animate-[slide-in-left_260ms_cubic-bezier(0.22,1,0.36,1)] overflow-y-auto border-r border-white/10 bg-deep p-4 text-paper shadow-overlay"
          >
            <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
              <div className="absolute -top-16 right-0 h-40 w-40 rounded-full bg-brand/20 blur-3xl" />
            </div>
            <div className="relative mb-5 flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <BrandMark size="lg" className="rounded-2xl bg-white/5 p-1 ring-1 ring-white/10" />
                <div>
                  <p className="font-display text-base font-semibold text-white">Hospitality Plus</p>
                  <p className="text-[10px] uppercase tracking-[0.18em] text-white/55">{t("shell.navigation")}</p>
                </div>
              </div>
              <Button
                variant="ghost"
                className="h-10 min-h-10 w-10 rounded-full p-0 text-white hover:bg-white/10"
                aria-label={t("shell.closeMenu")}
                onClick={() => setDrawerOpen(false)}
              >
                <X size={ICON.md} />
              </Button>
            </div>
            <div className="relative">
              <SidebarNav
                groups={displayGroups}
                active={view}
                onSelect={select}
                pinnedIds={pinned}
                onTogglePin={togglePin}
                onPrefetch={(id) => void pageLoaders[id as LoaderId]?.()}
                onReorderPinned={(from, to) => reorderPinned(from, to)}
                onMovePinned={(id, direction) => movePinned(id, direction)}
                loading={!accessLoaded}
              />
            </div>
          </aside>
        </div>
      )}

      {/* Main column */}
      <div className="relative flex min-w-0 flex-1 flex-col">
        <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
          <div className="absolute -top-24 right-0 h-72 w-72 rounded-full bg-brand/[0.06] blur-3xl" />
          <div className="absolute top-40 -left-10 h-56 w-56 rounded-full bg-accent/[0.08] blur-3xl" />
        </div>
        <header className="sticky top-0 z-20 border-b border-line/80 bg-surface/85 px-3 py-2.5 backdrop-blur-xl supports-[backdrop-filter]:bg-surface/75 sm:px-5 sm:py-3 lg:px-8">
          <div className="flex flex-col gap-2.5 sm:gap-3">
            <div className="flex min-w-0 items-center gap-2 sm:gap-3">
              <Button
                variant="ghost"
                className="h-10 min-h-10 w-10 shrink-0 rounded-xl p-0 lg:hidden"
                aria-label={t("shell.openMenu")}
                onClick={() => setDrawerOpen(true)}
              >
                <Menu size={ICON.lg} />
              </Button>
              <div className="min-w-0 flex-1">
                <Breadcrumbs group={activeGroup?.label} label={activeLabel} onHome={() => select("home")} />
                <p className="mt-0.5 hidden truncate text-xs text-muted sm:block">
                  {activeTenant?.tenant_name ? t("shell.workspaceLabel", { name: activeTenant.tenant_name }) : t("shell.workspaceFallback")}
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-1 sm:gap-2">
                <div className="hidden w-52 md:block lg:w-60">
                  <label htmlFor="property-switcher" className="sr-only">
                    {t("shell.property")}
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
                    aria-label={t("shell.quickCreate")}
                    className="flex min-h-10 w-10 cursor-pointer list-none items-center justify-center gap-1.5 rounded-full bg-brand-strong text-sm font-semibold text-white shadow-glow transition-all hover:-translate-y-0.5 hover:brightness-95 dark:bg-brand dark:text-deep sm:h-10 sm:w-auto sm:justify-start sm:px-4 [&::-webkit-details-marker]:hidden"
                  >
                    <Plus size={ICON.sm} aria-hidden="true" />
                    <span className="hidden sm:inline">{t("shell.new")}</span>
                  </summary>
                  <div className="absolute right-0 z-20 mt-2 w-60 animate-[scale-in_180ms_ease-out] rounded-card border border-line bg-surface/95 p-1.5 shadow-overlay backdrop-blur">
                    <p className="px-2.5 py-2 text-xs font-semibold uppercase tracking-[0.14em] text-muted">{t("shell.quickCreate")}</p>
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
                          className="flex w-full items-center gap-2.5 rounded-xl px-2.5 py-2.5 text-left text-sm transition-all hover:bg-brand-soft/60 focus-visible:bg-brand-soft/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                        >
                          <span className="grid h-7 w-7 place-items-center rounded-lg bg-canvas text-muted ring-1 ring-line">
                            <Icon size={ICON.sm} aria-hidden="true" />
                          </span>
                          {action.label}
                        </button>
                      );
                    })}
                  </div>
                </details>
                <div className="hidden items-center gap-2 text-xs text-muted xl:flex" aria-live="polite">
                  {fetching > 0 ? <span>{t("shell.syncing")}</span> : lastSyncedAt ? <span>{t("shell.lastSynced", { time: formatTime(lastSyncedAt) })}</span> : null}
                </div>
                <Tooltip label={t("shell.refresh")}>
                  <Button
                    variant="secondary"
                    className="h-10 min-h-10 w-10 rounded-full p-0"
                    aria-label={t("shell.refresh")}
                    onClick={() => void queryClient.invalidateQueries()}
                    disabled={fetching > 0}
                  >
                    <RefreshCw size={ICON.md} className={cn(fetching > 0 && "animate-spin")} aria-hidden="true" />
                  </Button>
                </Tooltip>
                {visibleIds.has("notifications") && (
                  <Suspense fallback={null}>
                    <NotificationInbox token={session.access_token} onViewAll={() => select("notifications")} />
                  </Suspense>
                )}
                <Tooltip label={theme === "dark" ? t("shell.theme.light") : t("shell.theme.dark")}>
                  <Button variant="secondary" className="h-10 min-h-10 w-10 rounded-full p-0" aria-label={t("shell.action.toggleTheme")} onClick={toggleTheme}>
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
                {t("shell.property")}
              </label>
              <Combobox
                id="property-switcher-mobile"
                options={propertyOptions}
                value={propertyId ?? ""}
                onChange={chooseProperty}
                placeholder={t("shell.dashboard")}
              />
            </div>
          </div>
        </header>

        <main id="main-content" className="relative min-w-0 flex-1 px-3 pb-[calc(6.5rem+env(safe-area-inset-bottom))] pt-3 text-ink sm:px-5 sm:pb-8 sm:pt-5 lg:px-8 lg:pt-6">
          <div className="mx-auto min-h-full w-full max-w-[1600px]">
            <Suspense fallback={<PageSkeleton />}>
              <ErrorBoundary key={view}>
                <div key={view} className="motion-safe:animate-[fade-up_320ms_cubic-bezier(0.22,1,0.36,1)_both]">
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
                      {view === "home" && (
                        <Home
                          token={session.access_token}
                          onNavigate={select}
                          canCheckIn={granted.has("pms.reservation.checkin")}
                          canCheckOut={granted.has("pms.reservation.checkout")}
                        />
                      )}
                      {view === "frontdesk" && <FrontDesk token={session.access_token} onNavigate={select} />}
                      {view === "roomplanner" && <RoomPlanner token={session.access_token} />}
                      {view === "calendar" && <Calendar token={session.access_token} />}
                      {view === "notifications" && <Notifications token={session.access_token} />}
                      {view === "integrations" && <Integrations token={session.access_token} />}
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
                                <div key={prefix} className="rounded-card border border-line bg-surface p-4 shadow-card transition-shadow hover:shadow-lift">
                                  <p className="mb-2.5 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
                                    {prefix}
                                    <span className="rounded-full bg-surface px-2 py-0.5 text-xs tabular-nums ring-1 ring-line">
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
        className="fixed inset-x-0 bottom-0 z-30 overflow-hidden border-t border-line/80 bg-surface/90 px-2 pb-[max(0.35rem,env(safe-area-inset-bottom))] pt-1.5 backdrop-blur-xl supports-[backdrop-filter]:bg-surface/80 lg:hidden"
      >
        <ul
          ref={tabsListRef}
          className="relative mx-auto grid max-w-lg gap-1 overflow-hidden rounded-2xl bg-canvas/60 p-1 ring-1 ring-line/60"
          style={{ gridTemplateColumns: `repeat(${Math.max(visibleTabs.length, 1)}, minmax(0, 1fr))` }}
        >
          {tabIndicator.visible && (
            <span
              aria-hidden="true"
              className="nav-liquid-indicator pointer-events-none absolute z-0 rounded-xl bg-surface shadow-[0_6px_16px_-10px_rgba(17,17,17,0.45)] ring-1 ring-line/70"
              style={{
                left: tabIndicator.left,
                width: tabIndicator.width,
                top: tabIndicator.top,
                height: tabIndicator.height,
              }}
            >
              <span key={view} className="nav-liquid-goo absolute inset-0" />
            </span>
          )}
          {visibleTabs.map((tab) => {
            const Icon = tab.icon;
            const isActive = view === tab.id;
            return (
              <li
                key={tab.id}
                ref={(el) => {
                  tabRefs.current[tab.id] = el;
                }}
                className="relative z-[1] min-w-0"
              >
                <a
                  href={`#${tab.id}`}
                  aria-current={isActive ? "page" : undefined}
                  onClick={() => visit(tab.id)}
                  className={cn(
                    "relative flex min-h-14 flex-col items-center justify-center gap-1 overflow-hidden rounded-xl px-1 py-2 text-xs font-medium leading-tight transition-all duration-200",
                    isActive
                      ? "text-brand-strong"
                      : "text-muted hover:bg-surface/70 hover:text-ink active:scale-[0.98]",
                  )}
                >
                  <span
                    className={cn(
                      "relative grid h-7 w-7 place-items-center rounded-lg transition-all duration-300",
                      isActive ? "scale-110 bg-brand-soft text-brand-strong shadow-[0_0_0_4px_rgb(var(--color-brand-soft)/0.7)]" : "text-current",
                    )}
                  >
                    <Icon size={18} aria-hidden="true" />
                  </span>
                  <span className={cn("relative max-w-full truncate transition-all duration-300", isActive ? "translate-y-0 opacity-100" : "opacity-90")}>{tab.label}</span>
                  {isActive && <span aria-hidden="true" className="absolute bottom-1 h-1 w-4 rounded-full bg-brand" />}
                </a>
              </li>
            );
          })}
        </ul>
      </nav>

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
