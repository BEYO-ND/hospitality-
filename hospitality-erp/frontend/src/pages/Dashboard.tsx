import { useEffect, useState } from "react";
import { getPermissions, type LoginResponse } from "../api";

interface Props {
  session: LoginResponse;
  onLogout: () => void;
}

export function Dashboard({ session, onLogout }: Props) {
  const [permissions, setPermissions] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getPermissions(session.access_token)
      .then(setPermissions)
      .catch((err: unknown) => setError(err instanceof Error ? err.message : "Failed to load permissions"));
  }, [session.access_token]);

  return (
    <main className="card">
      <header>
        <h1>Tenant dashboard</h1>
        <button onClick={onLogout}>Sign out</button>
      </header>
      <p>
        Tenant <code>{session.tenant_id}</code> · membership <code>{session.membership_id}</code>
      </p>
      <h2>Permissions</h2>
      {error && <p className="error">{error}</p>}
      {permissions.length === 0 ? <p>No permissions granted.</p> : <ul>{permissions.map((code) => <li key={code}>{code}</li>)}</ul>}
    </main>
  );
}
