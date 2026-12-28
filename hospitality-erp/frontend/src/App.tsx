import { lazy, Suspense, useEffect } from "react";
import { OfflineBanner } from "./components/feedback/offline-banner";
import { RetryStatusBar } from "./components/feedback/retry-status-bar";
import { toast } from "./components/ui/toast";
import { setUnauthorizedHandler } from "./api";
import { Toaster } from "./components/ui/toast";
import { applyTheme, useThemeStore } from "./store/theme";
import { useSessionStore } from "./store/session";
import { t } from "./i18n/messages";

const Login = lazy(() => import("./pages/Login").then((m) => ({ default: m.Login })));
const DashboardPage = lazy(() => import("./pages/Dashboard").then((m) => ({ default: m.Dashboard })));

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
      toast(t("session.expired"), "error");
    });
    return () => setUnauthorizedHandler(null);
  }, [clear]);

  return (
    <>
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-control focus:bg-surface focus:px-4 focus:py-2 focus:text-sm focus:text-ink focus:shadow-card"
      >
        {t("shell.skip")}
      </a>
      <a
        href="#sidebar-nav"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-16 focus:z-50 focus:rounded-control focus:bg-surface focus:px-4 focus:py-2 focus:text-sm focus:text-ink focus:shadow-card"
      >
        {t("shell.skipNav")}
      </a>
      <Suspense fallback={null}>
        {session ? <DashboardPage session={session} onLogout={clear} /> : <Login onLogin={setSession} />}
      </Suspense>
      <div className="pointer-events-none fixed inset-x-0 top-0 z-50 flex flex-col">
        <OfflineBanner />
        <RetryStatusBar />
      </div>
      <Toaster />
    </>
  );
}
