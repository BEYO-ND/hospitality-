import { useMutation } from "@tanstack/react-query";
import { Clock } from "lucide-react";
import { useEffect, useState } from "react";
import { refreshSession, type LoginResponse } from "../../api";
import { t } from "../../i18n/messages";
import { Button } from "../ui/button";
import { Modal } from "../ui/modal";
import { InlineError } from "../feedback/inline-error";

interface Props {
  /** Access-token expiry, epoch seconds. */
  expiresAt: number | null;
  session: LoginResponse;
  onRefreshed: (session: LoginResponse) => void;
  onSignOut: () => void;
}

const WARN_SECONDS = 60;

/** Countdown prompt shown a minute before the access token expires. */
export function SessionExpiryDialog({ expiresAt, session, onRefreshed, onSignOut }: Props) {
  const [now, setNow] = useState(() => Math.floor(Date.now() / 1000));

  useEffect(() => {
    if (!expiresAt) {
      return;
    }
    const interval = setInterval(() => setNow(Math.floor(Date.now() / 1000)), 1000);
    return () => clearInterval(interval);
  }, [expiresAt]);

  const refresh = useMutation({
    mutationFn: () => refreshSession(session.refresh_token, localStorage.getItem("hospitality-last-tenant") ?? ""),
    onSuccess: (next) => onRefreshed(next),
  });

  const remaining = expiresAt === null ? null : expiresAt - now;
  if (remaining === null || remaining > WARN_SECONDS) {
    return null;
  }

  const expired = remaining <= 0;
  const minutes = Math.max(0, Math.floor(remaining / 60));
  const seconds = Math.max(0, remaining % 60);
  const time = `${minutes}:${String(seconds).padStart(2, "0")}`;

  return (
    <Modal open onClose={() => {}} dismissible={false} title={expired ? t("session.expiredTitle") : t("session.countdownTitle")}>
      <div className="grid gap-4">
        <p className="flex items-center gap-2 text-sm text-muted">
          <Clock size={14} aria-hidden="true" />
          {expired ? t("session.expiredBody") : t("session.countdownBody", { time })}
        </p>
        <div aria-hidden="true" className="h-1 overflow-hidden rounded-full bg-canvas">
          <div
            className="h-full rounded-full bg-brand transition-[width] duration-1000 ease-linear"
            style={{ width: `${Math.max(0, Math.min(100, (remaining / WARN_SECONDS) * 100))}%` }}
          />
        </div>
        {refresh.error && <InlineError error={refresh.error} />}
        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="secondary" onClick={onSignOut}>
            {t("session.signOutNow")}
          </Button>
          <Button onClick={() => refresh.mutate()} disabled={refresh.isPending}>
            {refresh.isPending ? t("session.refreshing") : t("session.staySignedIn")}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
