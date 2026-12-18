import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import { Button } from "../components/ui/button";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { ApiError, login, type LoginResponse } from "../api";

interface Props {
  onLogin: (session: LoginResponse) => void;
}

function friendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 401) {
      return "Email, password or tenant code is incorrect.";
    }
    if (error.status === 403) {
      return "This account has no active membership in that tenant.";
    }
    if (error.status >= 500) {
      return "The server is unavailable. Try again later.";
    }
    return error.detail || error.message;
  }
  if (error instanceof TypeError) {
    return "Cannot reach the server.";
  }
  return error instanceof Error ? error.message : "Login failed";
}

export function Login({ onLogin }: Props) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tenantCode, setTenantCode] = useState(() => localStorage.getItem("hospitality-last-tenant") ?? "");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      localStorage.setItem("hospitality-last-tenant", tenantCode);
      onLogin(await login(email, password, tenantCode));
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main
      id="main-content"
      className="mx-auto mt-24 w-full max-w-md rounded-xl border border-gray-200 bg-white p-8 shadow-lg"
    >
      <h1 className="mb-6 text-2xl font-semibold text-gray-900">Hospitality ERP</h1>
      <form onSubmit={submit} className="grid gap-4">
        <Field label="Email">
          <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </Field>
        <Field label="Password">
          <div className="flex gap-2">
            <Input
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
            <Button
              type="button"
              variant="secondary"
              aria-label={showPassword ? "Hide password" : "Show password"}
              onClick={() => setShowPassword((value) => !value)}
            >
              {showPassword ? <EyeOff size={14} /> : <Eye size={14} />}
            </Button>
          </div>
        </Field>
        <Field label="Tenant code" hint="Shown in your invitation or by your administrator">
          <Input value={tenantCode} onChange={(e) => setTenantCode(e.target.value)} required />
        </Field>
        <Button type="submit" disabled={busy}>
          {busy ? "Signing in..." : "Sign in"}
        </Button>
      </form>
      {error && <p className="mt-4 text-sm text-red-700">{error}</p>}
    </main>
  );
}
