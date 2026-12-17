import { useEffect, useState } from "react";
import { getPermissions, type LoginResponse } from "../api";
import { Button } from "../components/ui/button";
import { FolioDetailPage } from "./FolioDetail";
import { Reservations } from "./Reservations";

interface Props {
  session: LoginResponse;
  onLogout: () => void;
}

type View = "reservations" | "folio" | "permissions";

const views: { id: View; label: string }[] = [
  { id: "reservations", label: "Reservations" },
  { id: "folio", label: "Folio" },
  { id: "permissions", label: "Permissions" },
];

export function Dashboard({ session, onLogout }: Props) {
  const [view, setView] = useState<View>("reservations");
  const [permissions, setPermissions] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getPermissions(session.access_token)
      .then(setPermissions)
      .catch((err: unknown) => setError(err instanceof Error ? err.message : "Failed to load permissions"));
  }, [session.access_token]);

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
      {view === "permissions" && (
        <section>
          <h2 className="mb-2 text-lg font-semibold">Permissions</h2>
          {error && <p className="text-sm text-red-700">{error}</p>}
          {permissions.length === 0 ? (
            <p className="text-sm text-gray-600">No permissions granted.</p>
          ) : (
            <ul className="list-disc pl-5 text-sm">
              {permissions.map((code) => (
                <li key={code}>{code}</li>
              ))}
            </ul>
          )}
        </section>
      )}
    </main>
  );
}
