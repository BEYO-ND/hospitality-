import { useQuery } from "@tanstack/react-query";
import {
  BarChart3,
  Building2,
  CalendarDays,
  CreditCard,
  KeyRound,
  Landmark,
  Menu,
  Moon,
  Package,
  ShieldCheck,
  Shirt,
  ShoppingCart,
  Sun,
  Utensils,
  Users,
  Wallet,
  X,
} from "lucide-react";
import { lazy, Suspense, useEffect, useMemo, useState } from "react";
import { listProperties, type LoginResponse } from "../api";
import { api } from "../api/client";
import { PageHeader } from "../components/layout/page";
import { CommandPalette } from "../components/layout/command-palette";
import { NotFound } from "../components/feedback/not-found";
import { PermissionDenied } from "../components/feedback/permission-denied";
import { AccountMenu } from "../components/layout/account-menu";
import { Breadcrumbs } from "../components/layout/breadcrumbs";
import { ErrorBoundary } from "../components/feedback/error-boundary";
import { ShortcutsHelp } from "../components/layout/shortcuts-help";
import { filterNavGroups, SidebarNav, type NavGroup } from "../components/layout/sidebar";
import { Badge } from "../components/ui/badge";
import { Skeleton } from "../components/ui/skeleton";
import { Button } from "../components/ui/button";
import { Tooltip } from "../components/ui/tooltip";
import { useThemeStore } from "../store/theme";
import { usePropertyStore } from "../store/property";
import { useNavigationStore } from "../store/navigation";
import { decodeExp } from "../lib/jwt";
import { toast } from "../components/ui/toast";
import { useHashRoute } from "../lib/use-hash-route";
import { Select } from "../components/ui/select";

interface Props {
  session: LoginResponse;
  onLogout: () => void;
}

const pageLoaders = {
  access: () => import("./Access"),
  billing: () => import("./Billing"),
  finance: () => import("./Finance"),
  folio: () => import("./FolioDetail"),
  housekeeping: () => import("./Housekeeping"),
  hr: () => import("./Hr"),
  inventory: () => import("./Inventory"),
  laundry: () => import("./Laundry"),
  platform: () => import("./PlatformAdmin"),
  procurement: () => import("./Procurement"),
  reports: () => import("./Reports"),
  reservations: () => import("./Reservations"),
  restaurant: () => import("./Restaurant"),
} as const;

type LoaderId = keyof typeof pageLoaders;

const Access = lazy(() => pageLoaders.access().then((module) => ({ default: module.Access })));
const Billing = lazy(() => pageLoaders.billing().then((module) => ({ default: module.Billing })));
const Finance = lazy(() => pageLoaders.finance().then((module) => ({ default: module.Finance })));
const FolioDetailPage = lazy(() => pageLoaders.folio().then((module) => ({ default: module.FolioDetailPage })));
const Housekeeping = lazy(() => pageLoaders.housekeeping().then((module) => ({ default: module.Housekeeping })));
const Hr = lazy(() => pageLoaders.hr().then((module) => ({ default: module.Hr })));
const Inventory = lazy(() => pageLoaders.inventory().then((module) => ({ default: module.Inventory })));
const Laundry = lazy(() => pageLoaders.laundry().then((module) => ({ default: module.Laundry })));
const PlatformAdmin = lazy(() => pageLoaders.platform().then((module) => ({ default: module.PlatformAdmin })));
const Procurement = lazy(() => pageLoaders.procurement().then((module) => ({ default: module.Procurement })));
const Reports = lazy(() => pageLoaders.reports().then((module) => ({ default: module.Reports })));
const Reservations = lazy(() => pageLoaders.reservations().then((module) => ({ default: module.Reservations })));
const Restaurant = lazy(() => pageLoaders.restaurant().then((module) => ({ default: module.Restaurant })));

const groups: NavGroup[] = [
  {
    label: "Front office",
    items: [
      { id: "reservations", label: "Reservations", icon: CalendarDays, permissions: ["pms.reservation.read"] },
      { id: "folio", label: "Folio", icon: Wallet, permissions: ["guests.folio.read"] },
      {
        id: "housekeeping",
        label: "Housekeeping",
        icon: Building2,
        permissions: ["operations.housekeeping.read", "operations.room_status.read"],
      },
    ],
  },
  {
    label: "Sales",
    items: [{ id: "restaurant", label: "Restaurant", icon: Utensils }],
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
    items: [{ id: "hr", label: "HR", icon: Users }],
  },
  {
    label: "Administration",
    items: [
      {
        id: "access",
        label: "Access",
        icon: ShieldCheck,
        permissions: ["identity.role.read", "identity.membership.read"],
      },
      { id: "platform", label: "Platform Admin", icon: Building2 },
      { id: "reports", label: "Reports", icon: BarChart3, permissions: ["reporting.read"] },
      { id: "permissions", label: "Permissions", icon: KeyRound },
    ],
  },
];

export function Dashboard({ session, onLogout }: Props) {
  const [view, navigate] = useHashRoute("reservations");
  const [drawerOpen, setDrawerOpen] = useState(false);
  const theme = useThemeStore((state) => state.theme);
  const toggleTheme = useThemeStore((state) => state.toggle);
  const recent = useNavigationStore((state) => state.recent);
  const pinned = useNavigationStore((state) => state.pinned);
  const visit = useNavigationStore((state) => state.visit);
  const togglePin = useNavigationStore((state) => state.togglePin);
  const propertyId = usePropertyStore((state) => state.propertyId);
  const setPropertyId = usePropertyStore((state) => state.setPropertyId);
  const properties = useQuery({
    queryKey: ["properties"],
    queryFn: () => listProperties(session.access_token),
  });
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
  const granted = new Set(permissions.data ?? []);
  const visibleGroups = permissions.data ? filterNavGroups(groups, granted) : groups;

  const knownIds = useMemo(() => new Set(groups.flatMap((group) => group.items.map((item) => item.id))), []);
  const visibleIds = useMemo(
    () => new Set(visibleGroups.flatMap((group) => group.items.map((item) => item.id))),
    [visibleGroups],
  );
  const isKnown = knownIds.has(view);
  const isAllowed = !permissions.data || visibleIds.has(view);

  useEffect(() => {
    if (!permissions.data || window.location.hash) {
      return;
    }
    if (!visibleIds.has(view)) {
      navigate((visibleIds.values().next().value as string | undefined) ?? "permissions");
    }
  }, [permissions.data, view, navigate, visibleIds]);

  function select(id: string) {
    visit(id);
    navigate(id);
    setDrawerOpen(false);
  }

  const itemsById = new Map(groups.flatMap((group) => group.items).map((item) => [item.id, item]));
  const shortcutGroups: NavGroup[] = [
    {
      label: "Pinned",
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

  useEffect(() => {
    document.title = `${activeLabel} · Hospitality ERP`;
  }, [activeLabel]);

  useEffect(() => {
    const expiresAt = decodeExp(session.access_token);
    if (!expiresAt) {
      return;
    }
    const delay = expiresAt * 1000 - Date.now() - 60_000;
    if (delay <= 0) {
      return;
    }
    const timeout = setTimeout(() => toast("Your session expires in a minute.", "info"), delay);
    return () => clearTimeout(timeout);
  }, [session.access_token]);

  return (
    <div className="relative min-h-screen">
      {/* Ambient brand field: two slow-drifting color washes behind the shell. */}
      <div aria-hidden="true" className="pointer-events-none fixed inset-0 overflow-hidden">
        <div className="absolute -left-40 -top-48 h-[34rem] w-[34rem] rounded-full bg-brand/[0.07] blur-3xl animate-[aurora-drift_26s_ease-in-out_infinite] motion-reduce:animate-none" />
        <div className="absolute -right-48 top-1/3 h-[30rem] w-[30rem] rounded-full bg-accent/[0.08] blur-3xl animate-[aurora-drift_32s_ease-in-out_infinite_reverse] motion-reduce:animate-none" />
      </div>

      <div className="relative mx-auto flex w-full max-w-7xl gap-6 px-4 pb-10 pt-6">
        <div
          key={view}
          aria-hidden="true"
          className="fixed left-0 top-0 z-50 h-0.5 w-full origin-left bg-gradient-to-r from-brand via-accent to-brand animate-[route-progress_400ms_ease-out] motion-reduce:hidden"
        />
        <aside className="glass sticky top-6 hidden w-64 shrink-0 self-start rounded-card border border-line/70 p-4 shadow-card lg:block">
          <div className="mb-5 flex items-center gap-2.5 px-1">
            <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-brand font-display text-lg font-semibold text-paper shadow-glow dark:text-deep">
              H
            </span>
            <span className="min-w-0">
              <span className="block truncate font-display text-[15px] font-semibold leading-tight text-ink">
                Hospitality <span className="text-brand">Plus</span>
              </span>
              <span className="block text-[10px] uppercase tracking-[0.18em] text-muted">ERP Suite</span>
            </span>
          </div>
          <SidebarNav
            groups={displayGroups}
            active={view}
            onSelect={select}
            pinnedIds={pinned}
            onTogglePin={togglePin}
            onPrefetch={(id) => void pageLoaders[id as LoaderId]?.()}
          />
        </aside>

        {drawerOpen && (
          <div className="fixed inset-0 z-30 flex lg:hidden">
            <button
              type="button"
              aria-label="Close menu"
              className="absolute inset-0 bg-ink/40 backdrop-blur-sm animate-fade-in"
              onClick={() => setDrawerOpen(false)}
            />
            <aside className="glass relative z-10 h-full w-72 animate-[slide-in-left_250ms_ease-out] overflow-y-auto p-4 shadow-lift">
              <div className="mb-4 flex items-center justify-between">
                <p className="font-display text-lg font-semibold text-ink">
                  Hospitality <span className="text-brand">Plus</span>
                </p>
                <Button variant="ghost" aria-label="Close menu" onClick={() => setDrawerOpen(false)}>
                  <X size={16} />
                </Button>
              </div>
              <SidebarNav
                groups={displayGroups}
                active={view}
                onSelect={select}
                pinnedIds={pinned}
                onTogglePin={togglePin}
                onPrefetch={(id) => void pageLoaders[id as LoaderId]?.()}
              />
            </aside>
          </div>
        )}

        <main
          id="main-content"
          className="glass relative min-w-0 flex-1 rounded-card border border-line/70 p-5 text-ink shadow-card sm:p-8"
        >
          <PageHeader
            title={
              <span className="flex items-center gap-2">
                <Button
                  variant="ghost"
                  className="lg:hidden"
                  aria-label="Open menu"
                  onClick={() => setDrawerOpen(true)}
                >
                  <Menu size={18} />
                </Button>
                Hospitality ERP
              </span>
            }
            subtitle={
              <>
                <Badge variant="muted">tenant {session.tenant_id.slice(0, 8)}</Badge>{" "}
                <Badge variant="muted">membership {session.membership_id.slice(0, 8)}</Badge>
              </>
            }
            actions={
              <>
                <Select
                  aria-label="Active property"
                  className="w-52"
                  value={propertyId ?? ""}
                  onChange={(event) => setPropertyId(event.target.value || null)}
                >
                  <option value="">All properties</option>
                  {(properties.data ?? []).map((property) => (
                    <option key={property.id} value={property.id}>
                      {property.code} - {property.name}
                    </option>
                  ))}
                </Select>
                <Tooltip label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}>
                  <Button variant="secondary" aria-label="Toggle theme" onClick={toggleTheme}>
                    {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
                  </Button>
                </Tooltip>
                <AccountMenu tenantId={session.tenant_id} membershipId={session.membership_id} onLogout={onLogout} />
              </>
            }
          />

          <Breadcrumbs group={activeGroup?.label} label={activeLabel} onHome={() => select("reservations")} />
          <div className="mt-6">
            <Suspense fallback={<Skeleton className="h-64 w-full" />}>
              <ErrorBoundary key={view}>
                <div className="animate-fade-up motion-reduce:animate-none">
                  {!isKnown && <NotFound onHome={() => select("reservations")} />}
                  {isKnown && !isAllowed && <PermissionDenied onHome={() => select("reservations")} />}
                  {isKnown && isAllowed && (
                    <>
                      {view === "reservations" && (
                        <Reservations token={session.access_token} defaultPropertyId={propertyId ?? undefined} />
                      )}
                      {view === "folio" && <FolioDetailPage token={session.access_token} />}
                      {view === "restaurant" && <Restaurant token={session.access_token} />}
                      {view === "inventory" && <Inventory token={session.access_token} />}
                      {view === "procurement" && <Procurement token={session.access_token} />}
                      {view === "hr" && <Hr token={session.access_token} />}
                      {view === "billing" && <Billing token={session.access_token} />}
                      {view === "housekeeping" && <Housekeeping token={session.access_token} />}
                      {view === "laundry" && <Laundry token={session.access_token} />}
                      {view === "finance" && <Finance token={session.access_token} />}
                      {view === "platform" && <PlatformAdmin token={session.access_token} />}
                      {view === "access" && <Access token={session.access_token} />}
                      {view === "reports" && <Reports token={session.access_token} />}
                      {view === "permissions" && (
                        <section>
                          <h2 className="mb-2 text-lg font-semibold">Permissions</h2>
                          {permissions.error && <p className="text-sm text-danger">{permissions.error.message}</p>}
                          {(permissions.data ?? []).length === 0 ? (
                            <p className="text-sm text-muted">No permissions granted.</p>
                          ) : (
                            <ul className="list-disc pl-5 text-sm">
                              {(permissions.data ?? []).map((code) => (
                                <li key={code}>{code}</li>
                              ))}
                            </ul>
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

        <CommandPalette groups={visibleGroups} onSelect={select} />
        <ShortcutsHelp />
      </div>
    </div>
  );
}
