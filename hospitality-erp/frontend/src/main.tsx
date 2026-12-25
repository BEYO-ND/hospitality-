import { QueryClientProvider } from "@tanstack/react-query";
import "@fontsource-variable/fraunces";
import "@fontsource-variable/inter";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import { ErrorBoundary } from "./components/feedback/error-boundary";
import { createQueryClient } from "./lib/query-client";
import "./index.css";

// After a new deployment, cached tabs may request old hashed chunks. Reload once.
function isChunkLoadError(message: string): boolean {
  return /Failed to fetch dynamically imported module|Importing a module script failed|ChunkLoadError/i.test(message);
}

window.addEventListener("vite:preloadError", (event) => {
  event.preventDefault();
  const key = "hp_chunk_reload";
  if (!sessionStorage.getItem(key)) {
    sessionStorage.setItem(key, "1");
    window.location.reload();
  }
});

window.addEventListener("unhandledrejection", (event) => {
  const message = event.reason instanceof Error ? event.reason.message : String(event.reason ?? "");
  if (!isChunkLoadError(message)) return;
  const key = "hp_chunk_reload";
  if (!sessionStorage.getItem(key)) {
    sessionStorage.setItem(key, "1");
    window.location.reload();
  }
});

window.addEventListener("load", () => {
  // Clear after a successful load so future deployments can recover once.
  sessionStorage.removeItem("hp_chunk_reload");
});

const queryClient = createQueryClient();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <ErrorBoundary>
        <App />
      </ErrorBoundary>
    </QueryClientProvider>
  </StrictMode>,
);
