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
import { useState } from "react";
import { getPermissions, type LoginResponse } from "../api";
import { PageHeader } from "../components/layout/page";
import { SidebarNav, type NavGroup } from "../components/layout/sidebar";
import { Button } from "../components/ui/button";
import { Tooltip } from "../components/ui/tooltip";
import { useThemeStore } from "../store/theme";
import { Access } from "./Access";
import { Billing } from "./Billing";
import { Finance } from "./Finance";
import { FolioDetailPage } from "./FolioDetail";
import { Housekeeping } from "./Housekeeping";
import { Hr } from "./Hr";
import { Inventory } from "./Inventory";
import { Laundry } from "./Laundry";
import { PlatformAdmin } from "./PlatformAdmin";
import { Procurement } from "./Procurement";
import { Reports } from "./Reports";
import { Reservations } from "./Reservations";
import { Restaurant } from "./Restaurant";

interface Props {
  session: LoginResponse;
  onLogout: () => void;
}

type View =
  | "reservations"
  | "folio"
  | "restaurant"
  | "inventory"
  | "procurement"
  | "hr"
  | "billing"
  | "housekeeping"
  | "laundry"
  | "finance"
  | "platform"
  | "access"
  | "reports"
  | "permissions";

const groups: NavGroup[] = [
  {
    label: "Front office",
    items: [
      { id: "reservations", label: "Reservations", icon: CalendarDays },
      { id: "folio", label: "Folio", icon: Wallet },
      { id: "housekeeping", label: "Housekeeping", icon: Building2 },
    ],
  },
  {
    label: "Sales",
    items: [{ id: "restaurant", label: "Restaurant", icon: Utensils }],
  },
  {
    label: "Stock",
    items: [
      { id: "inventory", label: "Inventory", icon: Package },
      { id: "procurement", label: "Procurement", icon: ShoppingCart },
      { id: "laundry", label: "Laundry", icon: Shirt },
    ],
  },
  {
    label: "Finance",
    items: [
      { id: "finance", label: "Finance", icon: Landmark },
      { id: "billing", label: "Billing", icon: CreditCard },
    ],
  },
  {
    label: "People",
    items: [{ id: "hr", label: "HR", icon: Users }],
  },
  {
    label: "Administration",
    items: [
      { id: "access", label: "Access", icon: ShieldCheck },
      { id: "platform", label: "Platform Admin", icon: Building2 },
      { id: "reports", label: "Reports", icon: BarChart3 },
      { id: "permissions", label: "Permissions", icon: KeyRound },
    ],
  },
];

export function Dashboard({ session, onLogout }: Props) {
  const [view, setView] = useState<View>("reservations");
  const [drawerOpen, setDrawerOpen] = useState(false);
  const theme = useThemeStore((state) => state.theme);
  const toggleTheme = useThemeStore((state) => state.toggle);
  const permissions = useQuery({
    queryKey: ["permissions"],
    queryFn: () => getPermissions(session.access_token),
  });

  function select(id: string) {
    setView(id as View);
    setDrawerOpen(false);
  }

  return (
    <div className="mx-auto mt-10 flex w-full max-w-6xl gap-6 px-4 pb-10">
      <aside className="hidden w-60 shrink-0 self-start rounded-card border border-line bg-surface p-4 shadow-card lg:block">
        <p className="mb-4 px-2 text-lg font-semibold text-ink">Hospitality ERP</p>
        <SidebarNav groups={groups} active={view} onSelect={select} />
      </aside>

      {drawerOpen && (
        <div className="fixed inset-0 z-30 flex lg:hidden">
          <div className="absolute inset-0 bg-ink/40" onClick={() => setDrawerOpen(false)} />
          <aside className="relative z-10 h-full w-72 overflow-y-auto bg-surface p-4">
            <div className="mb-4 flex items-center justify-between">
              <p className="text-lg font-semibold text-ink">Hospitality ERP</p>
              <Button variant="ghost" aria-label="Close menu" onClick={() => setDrawerOpen(false)}>
                <X size={16} />
              </Button>
            </div>
            <SidebarNav groups={groups} active={view} onSelect={select} />
          </aside>
        </div>
      )}

      <main className="min-w-0 flex-1 rounded-card border border-line bg-surface p-6 text-ink shadow-card sm:p-8">
        <PageHeader
          title={
            <span className="flex items-center gap-2">
              <Button variant="ghost" className="lg:hidden" aria-label="Open menu" onClick={() => setDrawerOpen(true)}>
                <Menu size={18} />
              </Button>
              Hospitality ERP
            </span>
          }
          subtitle={
            <>
              Tenant <code className="rounded bg-canvas px-1">{session.tenant_id}</code> · membership{" "}
              <code className="rounded bg-canvas px-1">{session.membership_id}</code>
            </>
          }
          actions={
            <>
              <Tooltip label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}>
                <Button variant="secondary" aria-label="Toggle theme" onClick={toggleTheme}>
                  {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
                </Button>
              </Tooltip>
              <Button variant="secondary" onClick={onLogout}>
                Sign out
              </Button>
            </>
          }
        />

        <div className="mt-6">
          {view === "reservations" && <Reservations token={session.access_token} />}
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
        </div>
      </main>
    </div>
  );
}
