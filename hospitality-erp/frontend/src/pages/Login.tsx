import { useState } from "react";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { login, type LoginResponse } from "../api";

interface Props {
  onLogin: (session: LoginResponse) => void;
}

export function Login({ onLogin }: Props) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tenantCode, setTenantCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onLogin(await login(email, password, tenantCode));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main id="main-content" className="mx-auto mt-24 w-full max-w-md rounded-xl border border-gray-200 bg-white p-8 shadow-lg">
      <h1 className="mb-6 text-2xl font-semibold text-gray-900">Hospitality ERP</h1>
      <form onSubmit={submit} className="grid gap-4">
        <label className="grid gap-1 text-sm font-medium">
          Email
          <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </label>
        <label className="grid gap-1 text-sm font-medium">
          Password
          <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </label>
        <label className="grid gap-1 text-sm font-medium">
          Tenant code
          <Input value={tenantCode} onChange={(e) => setTenantCode(e.target.value)} required />
        </label>
        <Button type="submit" disabled={busy}>
          {busy ? "Signing in..." : "Sign in"}
        </Button>
      </form>
      {error && <p className="mt-4 text-sm text-red-700">{error}</p>}
    </main>
  );
}
