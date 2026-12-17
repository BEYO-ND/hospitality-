import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { getPermissions, type LoginResponse } from "../api";
import { Button } from "../components/ui/button";
import { FolioDetailPage } from "./FolioDetail";
import { Access } from "./Access";
import { Billing } from "./Billing";
import { Finance } from "./Finance";
import { Housekeeping } from "./Housekeeping";
import { Laundry } from "./Laundry";
import { PlatformAdmin } from "./PlatformAdmin";
import { Hr } from "./Hr";
import { Inventory } from "./Inventory";
import { Procurement } from "./Procurement";
import { Reports } from "./Reports";
import { Restaurant } from "./Restaurant";
import { Reservations } from "./Reservations";

interface Props {
  session: LoginResponse;
  onLogout: () => void;
}

type View = "reservations" | "folio" | "restaurant" | "inventory" | "procurement" | "hr" | "billing" | "housekeeping" | "laundry" | "finance" | "platform" | "access" | "reports" | "permissions";

const views: { id: View; label: string }[] = [
  { id: "reservations", label: "Reservations" },
  { id: "folio", label: "Folio" },
  { id: "restaurant", label: "Restaurant" },
  { id: "inventory", label: "Inventory" },
  { id: "procurement", label: "Procurement" },
  { id: "hr", label: "HR" },
  { id: "billing", label: "Billing" },
  { id: "housekeeping", label: "Housekeeping" },
  { id: "laundry", label: "Laundry" },
  { id: "finance", label: "Finance" },
  { id: "platform", label: "Platform Admin" },
  { id: "access", label: "Access" },
  { id: "reports", label: "Reports" },
  { id: "permissions", label: "Permissions" },
];

export function Dashboard({ session, onLogout }: Props) {
  const [view, setView] = useState<View>("reservations");
  const permissions = useQuery({
    queryKey: ["permissions"],
    queryFn: () => getPermissions(session.access_token),
  });

  return (
    <main className="mx-auto mt-10 w-full max-w-5xl rounded-xl border border-gray-200 bg-white p-8 shadow-lg">
      <header className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold text-gray-900">Hospitality ERP</h1>
        <Button variant="secondary" onClick={onLogout}>
          Sign out
        </Button>
      </header>
      <p className="mt-2 text-sm text-gray-600">
        Tenant <code className="rounded bg-gray-100 px-1">{session.tenant_id}</code> · membership{" "}
        <code className="rounded bg-gray-100 px-1">{session.membership_id}</code>
      </p>
      <nav className="my-6 flex gap-2">
        {views.map((item) => (
          <Button key={item.id} variant={view === item.id ? "default" : "secondary"} onClick={() => setView(item.id)}>
            {item.label}
          </Button>
        ))}
      </nav>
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
          {permissions.error && <p className="text-sm text-red-700">{permissions.error.message}</p>}
          {(permissions.data ?? []).length === 0 ? (
            <p className="text-sm text-gray-600">No permissions granted.</p>
          ) : (
            <ul className="list-disc pl-5 text-sm">
              {(permissions.data ?? []).map((code) => (
                <li key={code}>{code}</li>
              ))}
            </ul>
          )}
        </section>
      )}
    </main>
  );
}
