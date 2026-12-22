import { ArrowRight, Eye, EyeOff, Loader2, ShieldCheck, Sparkles } from "lucide-react";
import { useRef, useState } from "react";
import { Button } from "../components/ui/button";
import { Field } from "../components/ui/field";
import { FormErrorSummary } from "../components/ui/form-error-summary";
import { Input } from "../components/ui/input";
import { acceptInvitation, ApiError, login, type LoginResponse } from "../api";
import { ICON } from "../lib/icons";
import { toast } from "../components/ui/toast";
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

const HIGHLIGHTS = [t("login.highlight.frontDesk"), t("login.highlight.housekeeping"), t("login.highlight.finance")];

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
    const firstInvalid = ["email", "password", "tenantCode"].find((name) => next[name]);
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
    <main id="main-content" className="relative grid min-h-screen overflow-hidden bg-canvas md:grid-cols-[1.1fr_1fr]">
      {/* Brand panel: full-bleed half of the screen */}
      <section className="on-deep hero-sunrise grain relative hidden flex-col justify-between overflow-hidden bg-deep p-12 text-paper md:flex lg:p-16">
        <div aria-hidden="true" className="pointer-events-none absolute inset-0">
          <div className="absolute -right-24 -top-24 h-96 w-96 rounded-full bg-brand/30 blur-3xl motion-safe:animate-[aurora-drift_24s_ease-in-out_infinite]" />
          <div className="absolute -bottom-32 -left-20 h-80 w-80 rounded-full bg-accent/20 blur-3xl motion-safe:animate-[aurora-drift_30s_ease-in-out_infinite_reverse]" />
          <div className="absolute right-16 top-1/2 h-56 w-56 animate-[float-slow_9s_ease-in-out_infinite] rounded-full border border-accent/30 motion-reduce:animate-none" />
          <div className="absolute right-24 top-[calc(50%+3rem)] h-56 w-56 animate-[float-slow_11s_ease-in-out_infinite_reverse] rounded-full border border-brand-soft/30 motion-reduce:animate-none" />
        </div>

        <div className="relative flex items-center gap-3">
          <span className="grid h-11 w-11 place-items-center rounded-2xl bg-brand-soft font-display text-xl font-semibold text-brand-strong shadow-[0_6px_18px_-6px_rgba(0,0,0,0.45)]">
            H
          </span>
          <span>
            <span className="block font-display text-lg font-semibold leading-tight text-white">
              Hospitality <span className="text-brand-soft dark:text-brand">Plus</span>
            </span>
            <span className="block text-[10px] uppercase tracking-[0.22em] text-white/60">{t("app.suite")}</span>
          </span>
        </div>

        <div className="relative max-w-lg">
          <p className="mb-4 text-[10px] font-semibold uppercase tracking-[0.3em] text-brand-soft/90">
            {t("login.eyebrow")}
          </p>
          <h1 className="type-display text-white">
            {t("login.hero.line1")}
            <br />
            {t("login.hero.line2")} <span className="text-[#FFD9A0]">{t("login.hero.accent")}</span>
          </h1>
          <p className="mt-5 max-w-sm text-sm leading-relaxed text-paper/75">{t("login.hero.subtitle")}</p>
          <ul className="mt-8 grid gap-3 text-sm text-paper/90">
            {HIGHLIGHTS.map((item) => (
              <li key={item} className="flex items-center gap-2.5">
                <span className="grid h-5 w-5 place-items-center rounded-full bg-white/10 text-[#FFD9A0]">
                  <Sparkles size={ICON.xs} aria-hidden="true" />
                </span>
                {item}
              </li>
            ))}
          </ul>
        </div>

        <p className="relative text-[10px] uppercase tracking-[0.22em] text-paper/50">
          {t("login.footer", { year: new Date().getFullYear() })}
        </p>
      </section>

      {/* Form panel: fills the other half, form centered at a comfortable measure */}
      <section className="relative flex items-center justify-center px-6 py-12">
        <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
          <div className="absolute -right-24 -top-24 h-80 w-80 rounded-full bg-brand/10 blur-3xl motion-safe:animate-[aurora-drift_22s_ease-in-out_infinite]" />
          <div className="absolute -bottom-32 -left-16 h-72 w-72 rounded-full bg-accent/15 blur-3xl motion-safe:animate-[aurora-drift_28s_ease-in-out_infinite_reverse]" />
        </div>

        <div className="relative w-full max-w-md animate-fade-up motion-reduce:animate-none">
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
              <ShieldCheck size={ICON.xs} className="text-brand" aria-hidden="true" />
              {t("login.secure")}
            </p>
            <h2 className="type-title">{t("app.name")}</h2>
            <p className="mt-1.5 text-sm text-muted">{t("login.welcome")}</p>
          </div>

          <form onSubmit={submit} noValidate className="grid gap-4">
            <FormErrorSummary
              errors={Object.fromEntries(Object.entries(fieldErrors).map(([name, message]) => [name, { message }]))}
              labels={{
                email: t("login.email"),
                password: t("login.password"),
                tenantCode: t("login.tenantCode"),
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
              />
            </Field>
            <Field label={t("login.password")} error={fieldErrors.password}>
              <div className="relative">
                <Input
                  ref={passwordRef}
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  className="pr-12"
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
                  className="absolute right-1.5 top-1/2 grid h-9 w-9 -translate-y-1/2 place-items-center rounded-control text-muted transition-colors hover:bg-brand-soft/60 hover:text-brand-strong"
                >
                  {showPassword ? <EyeOff size={ICON.md} /> : <Eye size={ICON.md} />}
                </button>
              </div>
            </Field>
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
              />
            </Field>
            {mode === "invite" && (
              <Field label={t("login.invitationToken")} error={fieldErrors.token}>
                <Input
                  aria-label={t("login.invitationToken")}
                  aria-invalid={fieldErrors.token ? true : undefined}
                  value={inviteToken}
                  onChange={(e) => {
                    setInviteToken(e.target.value);
                    clearField("token");
                  }}
                />
              </Field>
            )}
            <Button
              type="submit"
              disabled={busy}
              className="mt-1 h-12 w-full justify-between rounded-full pl-6 pr-2 text-[13px] font-semibold uppercase tracking-[0.08em]"
            >
              <span>{busy ? t("login.busy") : mode === "invite" ? t("login.acceptSubmit") : t("login.submit")}</span>
              <span aria-hidden="true" className="grid h-8 w-8 place-items-center rounded-full bg-white/15">
                {busy ? <Loader2 size={ICON.md} className="animate-spin" /> : <ArrowRight size={ICON.md} />}
              </span>
            </Button>
          </form>

          <button
            type="button"
            className="mt-3 text-sm font-medium text-brand-strong underline-offset-2 hover:underline"
            onClick={() => {
              setMode((current) => (current === "login" ? "invite" : "login"));
              setError(null);
              setFieldErrors({});
            }}
          >
            {mode === "login" ? t("login.acceptInvitation") : t("login.backToSignIn")}
          </button>

          {error && (
            <p
              role="alert"
              className="mt-4 animate-fade-up rounded-control border border-danger/25 bg-danger/10 px-3 py-2 text-sm text-danger motion-reduce:animate-none"
            >
              {error}
            </p>
          )}
        </div>
      </section>
    </main>
  );
}
