import { ArrowRight, Building2, Eye, EyeOff, Loader2, ShieldCheck, Sparkles, Star } from "lucide-react";
import { useRef, useState } from "react";
import { Button } from "../components/ui/button";
import { Field } from "../components/ui/field";
import { FormErrorSummary } from "../components/ui/form-error-summary";
import { Input } from "../components/ui/input";
import { acceptInvitation, ApiError, login, type LoginResponse } from "../api";
import { ICON } from "../lib/icons";
import { toast } from "../components/ui/toast";
import { t } from "../i18n/messages";
import { BrandMark, BrandWordmark } from "../components/layout/brand";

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

const HIGHLIGHTS = [t("login.highlight.frontDesk"), t("login.highlight.housekeeping"), t("login.highlight.finance")];

const TRUST_STATS = [
  { value: "24/7", label: "Operations ready" },
  { value: "All-in-one", label: "Front to back office" },
  { value: "Secure", label: "Role-based access" },
];

export function Login({ onLogin }: Props) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [tenantCode, setTenantCode] = useState(() => localStorage.getItem("hospitality-last-tenant") ?? "");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [mode, setMode] = useState<"login" | "invite">("login");
  const [inviteToken, setInviteToken] = useState("");
  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);
  const tenantRef = useRef<HTMLInputElement>(null);
  const tokenRef = useRef<HTMLInputElement>(null);
  const passwordId = "login-password";

  function validate(): Record<string, string> {
    const next: Record<string, string> = {};
    if (!email.trim()) {
      next.email = t("login.error.emailRequired");
    } else if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim())) {
      next.email = t("login.error.emailInvalid");
    }
    if (!password) {
      next.password = t("login.error.passwordRequired");
    }
    if (!tenantCode.trim()) {
      next.tenantCode = t("login.error.tenantRequired");
    }
    if (mode === "invite" && !inviteToken.trim()) {
      next.token = t("login.error.tokenRequired");
    }
    setFieldErrors(next);
    return next;
  }

  function focusField(name: string) {
    const refs: Record<string, React.RefObject<HTMLInputElement>> = {
      email: emailRef,
      password: passwordRef,
      tenantCode: tenantRef,
      token: tokenRef,
    };
    refs[name]?.current?.focus();
  }

  function clearField(name: string) {
    setFieldErrors((current) => {
      if (!(name in current)) {
        return current;
      }
      const next = { ...current };
      delete next[name];
      return next;
    });
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (busy) {
      return;
    }
    setError(null);
    const next = validate();
    const firstInvalid = ["email", "password", "tenantCode", "token"].find((name) => next[name]);
    if (firstInvalid) {
      focusField(firstInvalid);
      return;
    }
    setBusy(true);
    try {
      if (mode === "invite") {
        await acceptInvitation({ email, password, tenant_code: tenantCode, token: inviteToken.trim() });
        setMode("login");
        setInviteToken("");
        toast(t("login.accepted"), "success");
      } else {
        localStorage.setItem("hospitality-last-tenant", tenantCode);
        onLogin(await login(email, password, tenantCode));
      }
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main
      id="main-content"
      className="relative grid min-h-[100svh] overflow-hidden bg-canvas md:min-h-screen lg:grid-cols-[1.1fr_0.9fr]"
    >
      {/* Brand panel: full-bleed half of the screen */}
      <section className="on-deep hero-sunrise grain relative hidden flex-col justify-between overflow-hidden bg-deep p-10 text-paper md:flex lg:p-14 xl:p-16">
        <div aria-hidden="true" className="pointer-events-none absolute inset-0">
          <div className="absolute -right-24 -top-24 h-[28rem] w-[28rem] rounded-full bg-brand/35 blur-3xl motion-safe:animate-[aurora-drift_24s_ease-in-out_infinite]" />
          <div className="absolute -bottom-32 -left-20 h-96 w-96 rounded-full bg-accent/20 blur-3xl motion-safe:animate-[aurora-drift_30s_ease-in-out_infinite_reverse]" />
          <div className="absolute left-[12%] top-[18%] h-40 w-40 rounded-full border border-white/10 motion-safe:animate-[float-medium_12s_ease-in-out_infinite]" />
          <div className="absolute right-16 top-1/2 h-56 w-56 rounded-full border border-accent/30 motion-safe:animate-[float-slow_9s_ease-in-out_infinite]" />
          <div className="absolute right-24 top-[calc(50%+3rem)] h-56 w-56 rounded-full border border-brand-soft/30 motion-safe:animate-[float-slow_11s_ease-in-out_infinite_reverse]" />
          <div className="absolute bottom-24 right-24 grid gap-3 opacity-60">
            <div className="h-2 w-24 rounded-full bg-white/10" />
            <div className="h-2 w-16 rounded-full bg-accent/40" />
            <div className="h-2 w-20 rounded-full bg-brand/40" />
          </div>
        </div>

        <div className="relative flex items-center justify-between gap-4">
          <BrandWordmark className="max-w-[260px]" />
          <div className="hidden items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium tracking-wide text-paper/80 backdrop-blur lg:inline-flex">
            <span className="h-1.5 w-1.5 animate-[pulse-dot_2.4s_ease-in-out_infinite] rounded-full bg-accent text-accent" />
            Hospitality operations, unified
          </div>
        </div>

        <div className="relative max-w-xl">
          <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3 py-1 text-xs font-semibold uppercase tracking-[0.28em] text-brand-soft/90 backdrop-blur">
            <Star size={12} className="text-accent" aria-hidden="true" />
            {t("login.eyebrow")}
          </p>
          <h1 className="type-display text-white">
            {t("login.hero.line1")}
            <br />
            {t("login.hero.line2")} <span className="bg-gradient-to-r from-accent via-brand-soft to-accent bg-[length:200%_auto] bg-clip-text text-transparent motion-safe:animate-[gradient-shift_8s_ease_infinite]">{t("login.hero.accent")}</span>
          </h1>
          <p className="mt-5 max-w-md text-sm leading-relaxed text-paper/75 sm:text-base">{t("login.hero.subtitle")}</p>

          <ul className="mt-8 grid gap-3 text-sm text-paper/90">
            {HIGHLIGHTS.map((item, index) => (
              <li
                key={item}
                className="flex items-center gap-3 motion-safe:animate-[fade-up_500ms_ease-out_both]"
                style={{ animationDelay: `${120 + index * 90}ms` }}
              >
                <span className="grid h-8 w-8 place-items-center rounded-xl border border-white/10 bg-white/10 text-accent shadow-[inset_0_1px_0_rgba(255,255,255,0.12)]">
                  <Sparkles size={ICON.sm} aria-hidden="true" />
                </span>
                <span className="leading-snug">{item}</span>
              </li>
            ))}
          </ul>

          <div className="mt-10 grid max-w-lg grid-cols-3 gap-3">
            {TRUST_STATS.map((stat) => (
              <div
                key={stat.label}
                className="rounded-2xl border border-white/10 bg-white/[0.06] px-3 py-3 backdrop-blur-sm transition-transform duration-300 hover:-translate-y-0.5"
              >
                <p className="font-display text-lg font-semibold leading-none text-white">{stat.value}</p>
                <p className="mt-1.5 text-xs leading-snug text-paper/65">{stat.label}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="relative flex items-center justify-between gap-4 text-xs uppercase tracking-[0.22em] text-paper/50">
          <p>{t("login.footer", { year: new Date().getFullYear() })}</p>
          <p className="hidden items-center gap-2 sm:inline-flex">
            <Building2 size={12} aria-hidden="true" className="text-accent/80" />
            Built for modern hospitality teams
          </p>
        </div>
      </section>

      {/* Form panel: fills the other half, form centered at a comfortable measure */}
      <section className="relative flex items-center justify-center px-4 py-5 sm:px-6 sm:py-10 lg:px-10">
        <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
          <div className="absolute -right-24 -top-24 h-80 w-80 rounded-full bg-brand/10 blur-3xl motion-safe:animate-[aurora-drift_22s_ease-in-out_infinite]" />
          <div className="absolute -bottom-32 -left-16 h-72 w-72 rounded-full bg-accent/15 blur-3xl motion-safe:animate-[aurora-drift_28s_ease-in-out_infinite_reverse]" />
          <div className="absolute left-1/2 top-10 hidden h-40 w-40 -translate-x-1/2 rounded-full border border-brand/10 md:block" />
        </div>

        <div className="relative w-full max-w-md motion-safe:animate-[rise-in_500ms_cubic-bezier(0.22,1,0.36,1)_both]">
          {/* Mobile hero card */}
          <div className="relative mb-5 overflow-hidden rounded-[1.5rem] bg-deep p-5 text-paper shadow-card sm:p-6 md:hidden">
            <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
              <div className="absolute -right-12 -top-16 h-44 w-44 rounded-full bg-brand/30 blur-3xl motion-safe:animate-[aurora-drift_22s_ease-in-out_infinite]" />
              <div className="absolute -bottom-24 -left-10 h-40 w-40 rounded-full bg-accent/20 blur-3xl motion-safe:animate-[aurora-drift_26s_ease-in-out_infinite_reverse]" />
              <div className="absolute right-6 top-10 h-20 w-20 rounded-full border border-white/10 motion-safe:animate-[float-slow_9s_ease-in-out_infinite]" />
            </div>
            <div className="relative">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <BrandMark size="md" className="rounded-xl bg-white p-1.5 shadow-sm" />
                  <div>
                    <BrandWordmark className="max-h-9 max-w-[170px]" />
                    <p className="mt-1 text-xs uppercase tracking-[0.18em] text-paper/55">ERP Suite</p>
                  </div>
                </div>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/5 px-2.5 py-1 text-xs font-medium text-paper/75">
                  <span className="h-1.5 w-1.5 rounded-full bg-accent" />
                  Live
                </span>
              </div>
              <p className="mb-2 mt-5 text-xs font-semibold uppercase tracking-[0.24em] text-brand-soft/90">
                {t("login.eyebrow")}
              </p>
              <p className="font-display text-[2rem] font-medium leading-[1.05] tracking-tight text-white">
                {t("login.hero.line1")}
                <br />
                {t("login.hero.line2")} <span className="text-accent">{t("login.hero.accent")}</span>
              </p>
              <p className="mt-3 max-w-sm text-[13px] leading-relaxed text-paper/75">{t("login.hero.subtitle")}</p>
              <div className="mt-4 flex flex-wrap gap-2">
                {HIGHLIGHTS.slice(0, 2).map((item) => (
                  <span key={item} className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-2.5 py-1 text-xs leading-snug text-paper/85">
                    <Sparkles size={11} className="text-accent" aria-hidden="true" />
                    {item}
                  </span>
                ))}
              </div>
            </div>
          </div>

          <div className="rounded-[1.5rem] border border-line/70 bg-surface/95 p-5 shadow-card backdrop-blur-sm sm:p-7 md:rounded-[1.75rem] md:border md:bg-surface/95 md:p-8 md:shadow-card md:backdrop-blur-sm">
            <div className="mb-6">
              <p className="mb-3 inline-flex items-center gap-1.5 rounded-full bg-brand-soft/70 px-2.5 py-1 text-xs font-semibold uppercase tracking-[0.16em] text-brand-strong">
                <ShieldCheck size={ICON.xs} className="text-brand" aria-hidden="true" />
                {t("login.secure")}
              </p>
              <h2 className="type-title">{mode === "invite" ? t("login.acceptSubmit") : t("app.name")}</h2>
              <p className="mt-1.5 text-sm leading-relaxed text-muted">{t("login.welcome")}</p>
              {tenantCode.trim() ? (
                <p className="mt-3 inline-flex items-center gap-2 rounded-full border border-line bg-canvas/70 px-3 py-1.5 text-xs text-muted">
                  <Building2 size={12} className="text-brand-strong" aria-hidden="true" />
                  <span>{t("login.workspace")}: <span className="font-medium text-ink">{tenantCode.trim()}</span></span>
                </p>
              ) : null}
            </div>

            <form onSubmit={submit} noValidate className="grid gap-4">
              <FormErrorSummary
                errors={Object.fromEntries(Object.entries(fieldErrors).map(([name, message]) => [name, { message }]))}
                labels={{
                  email: t("login.email"),
                  password: t("login.password"),
                  tenantCode: t("login.tenantCode"),
                  token: t("login.invitationToken"),
                }}
                onJump={focusField}
              />
              <Field label={t("login.email")} error={fieldErrors.email}>
                <Input
                  ref={emailRef}
                  type="email"
                  autoComplete="username"
                  placeholder="you@hotel.com"
                  aria-invalid={fieldErrors.email ? true : undefined}
                  value={email}
                  onChange={(e) => {
                    setEmail(e.target.value);
                    clearField("email");
                  }}
                  className="h-12 bg-surface/80"
                />
              </Field>
              <div className="grid gap-1 text-sm font-medium">
                <label htmlFor={passwordId} className="flex items-center gap-1.5">
                  {t("login.password")}
                </label>
                <div className="relative">
                  <Input
                    id={passwordId}
                    ref={passwordRef}
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    className="h-12 bg-surface/80 pr-12"
                    aria-invalid={fieldErrors.password ? true : undefined}
                    value={password}
                    onChange={(e) => {
                      setPassword(e.target.value);
                      clearField("password");
                    }}
                  />
                  <button
                    type="button"
                    aria-label={showPassword ? t("login.hidePassword") : t("login.showPassword")}
                    onClick={() => setShowPassword((value) => !value)}
                    className="absolute right-1 top-1/2 inline-flex h-10 w-10 min-h-10 min-w-10 -translate-y-1/2 items-center justify-center rounded-full text-muted transition-all hover:bg-brand-soft/70 hover:text-brand-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand active:scale-95"
                  >
                    {showPassword ? <EyeOff size={ICON.md} /> : <Eye size={ICON.md} />}
                  </button>
                </div>
                {fieldErrors.password && (
                  <span role="alert" className="flex items-center gap-1 text-xs font-normal text-danger">
                    {fieldErrors.password}
                  </span>
                )}
              </div>
              <Field label={t("login.tenantCode")} help={t("login.tenantHint")} error={fieldErrors.tenantCode}>
                <Input
                  ref={tenantRef}
                  autoComplete="organization"
                  placeholder="e.g. grand-hotel"
                  aria-invalid={fieldErrors.tenantCode ? true : undefined}
                  value={tenantCode}
                  onChange={(e) => {
                    setTenantCode(e.target.value);
                    clearField("tenantCode");
                  }}
                  className="h-12 bg-surface/80"
                />
              </Field>
              {mode === "invite" && (
                <Field label={t("login.invitationToken")} error={fieldErrors.token}>
                  <Input
                    ref={tokenRef}
                    aria-label={t("login.invitationToken")}
                    aria-invalid={fieldErrors.token ? true : undefined}
                    value={inviteToken}
                    onChange={(e) => {
                      setInviteToken(e.target.value);
                      clearField("token");
                    }}
                    className="h-12 bg-surface/80"
                  />
                </Field>
              )}
              {error && (
                <p
                  role="alert"
                  className="animate-fade-up rounded-control border border-danger/25 bg-danger/10 px-3 py-2.5 text-sm text-danger motion-reduce:animate-none"
                >
                  {error}
                </p>
              )}
              <Button
                type="submit"
                disabled={busy}
                className="group mt-2 h-12 w-full justify-between rounded-full pl-6 pr-2 text-[13px] font-semibold uppercase tracking-[0.08em] shadow-[0_10px_24px_-10px_rgb(var(--color-brand)/0.7)] transition-all hover:-translate-y-0.5 hover:shadow-[0_16px_30px_-12px_rgb(var(--color-brand)/0.75)]"
              >
                <span>{busy ? t("login.busy") : mode === "invite" ? t("login.acceptSubmit") : t("login.submit")}</span>
                <span aria-hidden="true" className="grid h-8 w-8 place-items-center rounded-full bg-white/15 transition-transform duration-200 group-hover:translate-x-0.5">
                  {busy ? <Loader2 size={ICON.md} className="animate-spin" /> : <ArrowRight size={ICON.md} />}
                </span>
              </Button>
            </form>

            <div className="mt-5 flex flex-col gap-3 border-t border-line/70 pt-4 sm:flex-row sm:items-center sm:justify-between">
              <button
                type="button"
                className="min-h-10 self-start rounded-control px-1 py-1.5 text-sm font-medium text-brand-strong underline-offset-4 transition-colors hover:text-brand hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                onClick={() => {
                  setMode((current) => (current === "login" ? "invite" : "login"));
                  setError(null);
                  setFieldErrors({});
                }}
              >
                {mode === "login" ? t("login.acceptInvitation") : t("login.backToSignIn")}
              </button>
              <p className="text-xs leading-relaxed text-muted">
                <span className="inline-flex items-center gap-1.5">
                  <ShieldCheck size={12} className="text-success" aria-hidden="true" />
                  {t("login.protectedWorkspace")}
                </span>
                <span className="mx-2 text-line" aria-hidden="true">·</span>
                <span>{t("login.needHelp")}</span>
              </p>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
