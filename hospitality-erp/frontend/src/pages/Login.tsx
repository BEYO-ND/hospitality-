import { Eye, EyeOff, Loader2, ShieldCheck, Sparkles } from "lucide-react";
import { useState } from "react";
import { Button } from "../components/ui/button";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { ApiError, login, type LoginResponse } from "../api";
import { t } from "../i18n/messages";

interface Props {
  onLogin: (session: LoginResponse) => void;
}

function friendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 401) {
      return t("login.error.credentials");
    }
    if (error.status === 403) {
      return t("login.error.membership");
    }
    if (error.status >= 500) {
      return t("login.error.server");
    }
    return error.detail || error.message;
  }
  if (error instanceof TypeError) {
    return t("login.error.network");
  }
  return error instanceof Error ? error.message : t("login.error.generic");
}

const HIGHLIGHTS = ["Reservations & front desk", "Housekeeping in real time", "Finance, stock & people"];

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
      className="relative grid min-h-screen place-items-center overflow-hidden bg-canvas px-4 py-10"
    >
      {/* Ambient field: light green and light orange washes on the canvas */}
      <div aria-hidden="true" className="pointer-events-none absolute inset-0">
        <div className="absolute -left-32 -top-32 h-[32rem] w-[32rem] rounded-full bg-brand/15 blur-3xl animate-[aurora-drift_22s_ease-in-out_infinite] motion-reduce:animate-none" />
        <div className="absolute -bottom-40 -right-24 h-[30rem] w-[30rem] rounded-full bg-accent/20 blur-3xl animate-[aurora-drift_28s_ease-in-out_infinite_reverse] motion-reduce:animate-none" />
        <div className="absolute left-1/2 top-1/2 h-[26rem] w-[26rem] -translate-x-1/2 -translate-y-1/2 rounded-full bg-surface/60 blur-3xl" />
      </div>

      <div className="relative grid w-full max-w-4xl animate-scale-in overflow-hidden rounded-[1.5rem] border border-line bg-surface/90 shadow-lift backdrop-blur-xl motion-reduce:animate-none md:grid-cols-[1.05fr_1fr]">
        {/* Brand panel */}
        <section className="grain relative hidden flex-col justify-between overflow-hidden bg-deep p-10 text-paper md:flex">
          <div aria-hidden="true" className="pointer-events-none absolute inset-0">
            <div className="absolute -right-24 -top-24 h-72 w-72 rounded-full bg-brand/30 blur-3xl" />
            <div className="absolute -bottom-24 -left-16 h-64 w-64 rounded-full bg-accent/20 blur-3xl" />
            <div className="absolute right-10 top-1/2 h-40 w-40 rounded-full border border-accent/30 motion-safe:animate-[float-slow_9s_ease-in-out_infinite]" />
            <div className="absolute right-16 top-[calc(50%+2rem)] h-40 w-40 rounded-full border border-brand-soft/30 motion-safe:animate-[float-slow_11s_ease-in-out_infinite_reverse]" />
          </div>

          <div className="relative flex items-center gap-3">
            <span className="grid h-11 w-11 place-items-center rounded-2xl bg-brand-soft font-display text-xl font-semibold text-brand-strong shadow-[0_6px_18px_-6px_rgba(0,0,0,0.45)]">
              H
            </span>
            <span>
              <span className="block font-display text-lg font-semibold leading-tight text-white">
                Hospitality <span className="text-brand-soft dark:text-brand">Plus</span>
              </span>
              <span className="block text-[10px] uppercase tracking-[0.22em] text-white/60">ERP Suite</span>
            </span>
          </div>

          <div className="relative">
            <h1 className="font-display text-[2.15rem] font-medium leading-[1.15] tracking-tight text-white">
              Where every stay
              <br />
              feels <span className="text-[#FFD9A0]">effortless.</span>
            </h1>
            <p className="mt-4 max-w-xs text-sm leading-relaxed text-paper/75">
              One suite for reservations, housekeeping, finance and the people behind them.
            </p>
            <ul className="mt-7 grid gap-2.5 text-sm text-paper/90">
              {HIGHLIGHTS.map((item) => (
                <li key={item} className="flex items-center gap-2.5">
                  <span className="grid h-5 w-5 place-items-center rounded-full bg-white/10 text-[#FFD9A0]">
                    <Sparkles size={11} aria-hidden="true" />
                  </span>
                  {item}
                </li>
              ))}
            </ul>
          </div>

          <p className="relative text-xs text-paper/50">© {new Date().getFullYear()} Hospitality Plus</p>
        </section>

        {/* Form panel */}
        <section className="p-7 sm:p-10">
          <div className="mb-8 flex items-center gap-2.5 md:hidden">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-soft font-display text-lg font-semibold text-brand-strong">
              H
            </span>
            <span className="font-display text-base font-semibold">
              Hospitality <span className="text-brand-strong">Plus</span>
            </span>
          </div>

          <div className="mb-7">
            <p className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.18em] text-muted">
              <ShieldCheck size={12} className="text-brand" aria-hidden="true" />
              Secure sign in
            </p>
            <h2 className="font-display text-2xl font-semibold tracking-tight">{t("app.name")}</h2>
            <p className="mt-1 text-sm text-muted">Welcome back - sign in to your property workspace.</p>
          </div>

          <form onSubmit={submit} className="grid gap-4">
            <Field label={t("login.email")}>
              <Input
                type="email"
                autoComplete="username"
                placeholder="you@hotel.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </Field>
            <Field label={t("login.password")}>
              <div className="relative">
                <Input
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  className="pr-12"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
                <button
                  type="button"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  onClick={() => setShowPassword((value) => !value)}
                  className="absolute right-1.5 top-1/2 grid h-9 w-9 -translate-y-1/2 place-items-center rounded-control text-muted transition-colors hover:bg-brand-soft/60 hover:text-brand-strong"
                >
                  {showPassword ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
            </Field>
            <Field label={t("login.tenantCode")} hint={t("login.tenantHint")}>
              <Input
                autoComplete="organization"
                placeholder="e.g. grand-hotel"
                value={tenantCode}
                onChange={(e) => setTenantCode(e.target.value)}
                required
              />
            </Field>
            <Button type="submit" disabled={busy} className="mt-1 w-full">
              {busy && <Loader2 size={15} className="animate-spin" aria-hidden="true" />}
              {busy ? t("login.busy") : t("login.submit")}
            </Button>
          </form>

          {error && (
            <p
              role="alert"
              className="mt-4 animate-fade-up rounded-control border border-danger/25 bg-danger/10 px-3 py-2 text-sm text-danger motion-reduce:animate-none"
            >
              {error}
            </p>
          )}
        </section>
      </div>
    </main>
  );
}
