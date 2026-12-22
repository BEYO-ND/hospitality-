import { Keyboard, Moon, Sun, UserRound } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useThemeStore } from "../../store/theme";
import { Button } from "../ui/button";
import { ConfirmDialog } from "../ui/confirm-dialog";
import { CopyButton } from "../ui/copy-button";
import { t } from "../../i18n/messages";

interface Props {
  tenantId: string;
  membershipId: string;
  onLogout: () => void;
}

export function AccountMenu({ tenantId, membershipId, onLogout }: Props) {
  const [open, setOpen] = useState(false);
  const [confirmSignOut, setConfirmSignOut] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const theme = useThemeStore((state) => state.theme);
  const toggleTheme = useThemeStore((state) => state.toggle);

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
        <span className="ml-2 hidden text-xs sm:inline">{tenantId.slice(0, 8)}</span>
      </Button>
      {open && (
        <div
          role="menu"
          className="absolute right-0 z-20 mt-2 w-72 origin-top-right animate-scale-in rounded-card motion-reduce:animate-none border border-line bg-surface p-3 text-sm shadow-overlay"
        >
          <p className="type-caption uppercase">{t("account.tenant")}</p>
          <p className="mb-2 flex items-center gap-1 break-all font-mono text-xs text-ink">
            {tenantId} <CopyButton value={tenantId} label="tenant id" />
          </p>
          <p className="type-caption uppercase">{t("account.membership")}</p>
          <p className="mb-3 flex items-center gap-1 break-all font-mono text-xs text-ink">
            {membershipId} <CopyButton value={membershipId} label="membership id" />
          </p>

          <div className="mb-3 grid gap-0.5 border-t border-line pt-2">
            <button
              type="button"
              role="menuitem"
              onClick={toggleTheme}
              className="flex items-center justify-between rounded-control px-2 py-1.5 text-left transition-colors hover:bg-brand-soft/50"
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
              className="flex items-center gap-2 rounded-control px-2 py-1.5 text-left transition-colors hover:bg-brand-soft/50"
            >
              <Keyboard size={14} aria-hidden="true" />
              {t("account.shortcuts")}
            </button>
          </div>

          <Button variant="secondary" className="w-full" onClick={() => setConfirmSignOut(true)}>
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
    </div>
  );
}
