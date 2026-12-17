import { useState } from "react";
import { Dashboard } from "./pages/Dashboard";
import { Login } from "./pages/Login";
import type { LoginResponse } from "./api";

export default function App() {
  const [session, setSession] = useState<LoginResponse | null>(null);
  return session ? (
    <Dashboard session={session} onLogout={() => setSession(null)} />
  ) : (
    <Login onLogin={setSession} />
  );
}
