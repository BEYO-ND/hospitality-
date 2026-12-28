import { useQueryClient } from "@tanstack/react-query";
import { Loader2, WifiOff } from "lucide-react";
import { useEffect, useState } from "react";
import { t } from "../../i18n/messages";

/** Banner shown while offline, and while reconnected changes sync. */
export function OfflineBanner() {
  const queryClient = useQueryClient();
  const [offline, setOffline] = useState(() => typeof navigator !== "undefined" && !navigator.onLine);
  const [pending, setPending] = useState(0);
  const [reconnected, setReconnected] = useState(false);

  useEffect(() => {
    const goOnline = () => {
      setOffline(false);
      setReconnected(true);
    };
    const goOffline = () => setOffline(true);
    window.addEventListener("online", goOnline);
    window.addEventListener("offline", goOffline);
    return () => {
      window.removeEventListener("online", goOnline);
      window.removeEventListener("offline", goOffline);
    };
  }, []);

  useEffect(() => {
    const cache = queryClient.getMutationCache();
    const update = () => setPending(cache.getAll().filter((mutation) => mutation.state.status === "pending").length);
    update();
    return cache.subscribe(update);
  }, [queryClient]);

  useEffect(() => {
    if (reconnected && pending === 0) {
      setReconnected(false);
    }
  }, [reconnected, pending]);

  const syncing = !offline && reconnected && pending > 0;
  if (!offline && !syncing) {
    return null;
  }
  return (
    <div
      role="status"
      className={`pointer-events-auto flex w-full animate-fade-in items-center motion-reduce:animate-none justify-center gap-2 px-4 py-2 text-center text-xs font-semibold shadow-sm ${
        offline ? "bg-accent text-deep" : "bg-brand-strong text-white dark:bg-brand dark:text-deep"
      }`}
    >
      {offline ? (
        <WifiOff size={13} aria-hidden="true" />
      ) : (
        <Loader2 size={13} aria-hidden="true" className="animate-spin" />
      )}
      {offline ? (
        <>
          {t("offline.title")}{" "}
          {pending === 1
            ? t("offline.pendingOne")
            : pending > 1
              ? t("offline.pendingMany", { count: pending })
              : t("offline.message")}
        </>
      ) : (
        <>
          Back online - syncing {pending} change{pending === 1 ? "" : "s"}...
        </>
      )}
    </div>
  );
}
