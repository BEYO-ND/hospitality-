import { useEffect } from "react";
import { OfflineBanner } from "./components/feedback/offline-banner";
import { toast } from "./components/ui/toast";
import { setUnauthorizedHandler } from "./api";
import { Toaster } from "./components/ui/toast";
import { applyTheme, useThemeStore } from "./store/theme";
import { Dashboard } from "./pages/Dashboard";
import { Login } from "./pages/Login";
import { useSessionStore } from "./store/session";

export default function App() {
  const session = useSessionStore((state) => state.session);
  const setSession = useSessionStore((state) => state.setSession);
  const clear = useSessionStore((state) => state.clear);
  const theme = useThemeStore((state) => state.theme);

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      clear();
      toast("Your session expired. Please sign in again.", "error");
    });
    return () => setUnauthorizedHandler(null);
  }, [clear]);

  return (
    <>
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-control focus:bg-surface focus:px-4 focus:py-2 focus:text-sm focus:text-ink focus:shadow-card"
      >
        Skip to content
      </a>
      {session ? <Dashboard session={session} onLogout={clear} /> : <Login onLogin={setSession} />}
      <OfflineBanner />
      <Toaster />
    </>
  );
}
