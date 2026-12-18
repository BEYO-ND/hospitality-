import { useEffect } from "react";
import { setUnauthorizedHandler } from "./api";
import { Toaster } from "./components/ui/toast";
import { Dashboard } from "./pages/Dashboard";
import { Login } from "./pages/Login";
import { useSessionStore } from "./store/session";

export default function App() {
  const session = useSessionStore((state) => state.session);
  const setSession = useSessionStore((state) => state.setSession);
  const clear = useSessionStore((state) => state.clear);

  useEffect(() => {
    setUnauthorizedHandler(clear);
    return () => setUnauthorizedHandler(null);
  }, [clear]);

  return (
    <>
      {session ? <Dashboard session={session} onLogout={clear} /> : <Login onLogin={setSession} />}
      <Toaster />
    </>
  );
}
