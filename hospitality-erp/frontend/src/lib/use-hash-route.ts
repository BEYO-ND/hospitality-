import { useCallback, useEffect, useState } from "react";

function readHash(fallback: string): string {
  return window.location.hash.replace(/^#\/?/, "") || fallback;
}

/** Minimal hash-based route state: shareable, back-button friendly views. */
export function useHashRoute(fallback: string): [string, (id: string) => void] {
  const [route, setRoute] = useState(() => readHash(fallback));

  useEffect(() => {
    function onChange() {
      setRoute(readHash(fallback));
    }
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, [fallback]);

  const navigate = useCallback((id: string) => {
    window.location.hash = id;
    setRoute(id);
  }, []);

  return [route, navigate];
}
