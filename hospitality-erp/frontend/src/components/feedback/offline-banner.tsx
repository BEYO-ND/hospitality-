import { useEffect, useState } from "react";

/** Small banner shown while the browser reports no connection. */
export function OfflineBanner() {
  const [offline, setOffline] = useState(() => typeof navigator !== "undefined" && !navigator.onLine);

  useEffect(() => {
    const goOnline = () => setOffline(false);
    const goOffline = () => setOffline(true);
    window.addEventListener("online", goOnline);
    window.addEventListener("offline", goOffline);
    return () => {
      window.removeEventListener("online", goOnline);
      window.removeEventListener("offline", goOffline);
    };
  }, []);

  if (!offline) {
    return null;
  }
  return (
    <div
      role="status"
      className="fixed inset-x-0 top-0 z-50 bg-warning px-4 py-1 text-center text-xs font-medium text-white"
    >
      You are offline. Requests will fail until the connection returns.
    </div>
  );
}
