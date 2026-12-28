import { Keyboard, Moon, Sun, UserRound, Building2, Info, User } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { listMyTenants, switchTenant } from "../../api";
import { useSessionStore } from "../../store/session";
import { useThemeStore } from "../../store/theme";
import { toast } from "../ui/toast";
import { Button } from "../ui/button";
import { ConfirmDialog } from "../ui/confirm-dialog";
import { ProfileDialog } from "./profile-dialog";
import { AboutDialog } from "./about-dialog";
import { t } from "../../i18n/messages";

interface Props {
  tenantId: string;
  token: string;
  onLogout: () => void;
}

export function AccountMenu({ tenantId, token, onLogout }: Props) {
  const [open, setOpen] = useState(false);
  const [confirmSignOut, setConfirmSignOut] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [aboutOpen, setAboutOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const theme = useThemeStore((state) => state.theme);
  const toggleTheme = useThemeStore((state) => state.toggle);
  const setSession = useSessionStore((state) => state.setSession);
  const queryClient = useQueryClient();
  const tenants = useQuery({ queryKey: ["my-tenants"], queryFn: () => listMyTenants(token), enabled: open });
  const activeTenant = (tenants.data ?? []).find((row) => row.tenant_id === tenantId);
  const otherTenants = (tenants.data ?? []).filter((row) => row.tenant_id !== tenantId);
  const session = useSessionStore((state) => state.session);

  async function switchTo(nextTenantId: string) {
    try {
      const next = await switchTenant(token, nextTenantId);
      setSession(next);
      queryClient.clear();
      window.location.hash = "home";
      setOpen(false);
    } catch (error) {
      toast(error instanceof Error ? error.message : t("account.switchFailed"), "error");
    }
  }

  useEffect(() => {
    if (!open) {
      return;
    }
    function onPointerDown(event: MouseEvent) {
      if (ref.current && !ref.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  return (
    <div ref={ref} className="relative">
      <Button
        variant="secondary"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label="Account menu"
        onClick={() => setOpen((value) => !value)}
      >
        <UserRound size={16} aria-hidden="true" />
        <span className="hidden max-w-40 truncate text-xs sm:inline">{activeTenant?.tenant_name ?? t("shell.workspace")}</span>
      </Button>
      {open && (
        <div
          role="menu"
          className="absolute right-0 z-20 mt-2 w-72 origin-top-right animate-scale-in rounded-card motion-reduce:animate-none border border-line bg-surface p-3 text-sm shadow-overlay"
        >
          <p className="type-caption uppercase">{t("account.tenant")}</p>
          <p className="mb-3 truncate text-xs text-ink">
            {activeTenant?.tenant_name ?? t("shell.workspace")}
            {activeTenant?.tenant_code ? ` · ${activeTenant.tenant_code}` : ""}
          </p>

          <div className="mb-3 grid gap-0.5 border-t border-line pt-2">
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setOpen(false);
                setProfileOpen(true);
              }}
              className="flex items-center gap-2 rounded-control min-h-10 px-2.5 py-2 text-left transition-colors hover:bg-brand-soft/50 focus-visible:bg-brand-soft/50 focus-visible:outline-none"
            >
              <User size={14} aria-hidden="true" />
              {t("account.profile")}
            </button>
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setOpen(false);
                setAboutOpen(true);
              }}
              className="flex items-center gap-2 rounded-control min-h-10 px-2.5 py-2 text-left transition-colors hover:bg-brand-soft/50 focus-visible:bg-brand-soft/50 focus-visible:outline-none"
            >
              <Info size={14} aria-hidden="true" />
              {t("account.about")}
            </button>
            <button
              type="button"
              role="menuitem"
              onClick={toggleTheme}
              className="flex min-h-10 w-full items-center justify-between rounded-control px-2.5 py-2 text-left transition-colors hover:bg-brand-soft/50 focus-visible:bg-brand-soft/50 focus-visible:outline-none"
            >
              <span className="flex items-center gap-2">
                {theme === "dark" ? <Sun size={14} aria-hidden="true" /> : <Moon size={14} aria-hidden="true" />}
                {t("account.appearance")}
              </span>
              <span className="text-xs text-muted">{theme === "dark" ? "Dark" : "Light"}</span>
            </button>
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setOpen(false);
                window.dispatchEvent(new KeyboardEvent("keydown", { key: "?" }));
              }}
              className="flex items-center gap-2 rounded-control min-h-10 px-2.5 py-2 text-left transition-colors hover:bg-brand-soft/50 focus-visible:bg-brand-soft/50 focus-visible:outline-none"
            >
              <Keyboard size={14} aria-hidden="true" />
              {t("account.shortcuts")}
            </button>
          </div>

          {otherTenants.length > 0 && (
            <div className="mb-3 grid gap-0.5 border-t border-line pt-2">
              <p className="type-caption uppercase">{t("account.switchTenant")}</p>
              {otherTenants.map((row) => (
                <button
                  key={row.tenant_id}
                  type="button"
                  role="menuitem"
                  onClick={() => void switchTo(row.tenant_id)}
                  className="flex items-center gap-2 rounded-control min-h-10 px-2.5 py-2 text-left transition-colors hover:bg-brand-soft/50 focus-visible:bg-brand-soft/50 focus-visible:outline-none"
                >
                  <Building2 size={14} aria-hidden="true" />
                  <span className="min-w-0 flex-1 truncate">{row.tenant_name}</span>
                  <span className="text-xs text-muted">{row.tenant_code}</span>
                </button>
              ))}
            </div>
          )}

          <Button
            variant="secondary"
            className="w-full"
            onClick={() => {
              setOpen(false);
              setConfirmSignOut(true);
            }}
          >
            {t("account.signOut")}
          </Button>
        </div>
      )}

      <ConfirmDialog
        open={confirmSignOut}
        title={t("account.signOutTitle")}
        description={t("account.signOutDescription")}
        confirmLabel={t("account.signOut")}
        onCancel={() => setConfirmSignOut(false)}
        onConfirm={() => {
          setConfirmSignOut(false);
          setOpen(false);
          onLogout();
        }}
      />

      {session && (
        <ProfileDialog
          open={profileOpen}
          onClose={() => setProfileOpen(false)}
          token={token}
          membershipId={session.membership_id}
        />
      )}

      <AboutDialog open={aboutOpen} onClose={() => setAboutOpen(false)} />
    </div>
  );
}
