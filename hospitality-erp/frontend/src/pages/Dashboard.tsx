import { useEffect, useState } from "react";
import { getPermissions, type LoginResponse } from "../api";
import { FolioDetailPage } from "./FolioDetail";
import { Reservations } from "./Reservations";

interface Props {
  session: LoginResponse;
  onLogout: () => void;
}

type View = "reservations" | "folio" | "permissions";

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
    <main className="card wide">
      <header>
        <h1>Hospitality ERP</h1>
        <button onClick={onLogout}>Sign out</button>
      </header>
      <p>
        Tenant <code>{session.tenant_id}</code> · membership <code>{session.membership_id}</code>
      </p>
      <nav className="tabs">
        <button onClick={() => setView("reservations")}>Reservations</button>
        <button onClick={() => setView("folio")}>Folio</button>
        <button onClick={() => setView("permissions")}>Permissions</button>
      </nav>
      {view === "reservations" && <Reservations token={session.access_token} />}
      {view === "folio" && <FolioDetailPage token={session.access_token} />}
      {view === "permissions" && (
        <section>
          <h2>Permissions</h2>
          {error && <p className="error">{error}</p>}
          {permissions.length === 0 ? (
            <p>No permissions granted.</p>
          ) : (
            <ul>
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
