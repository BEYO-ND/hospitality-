import { useCallback, useEffect, useState } from "react";

function readHash(fallback: string): string {
  const raw = window.location.hash.replace(/^#\/?/, "");
  const route = raw.split("?")[0];
  return route || fallback;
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

function hashParts(): { route: string; params: URLSearchParams } {
  const raw = window.location.hash.replace(/^#\/?/, "");
  const index = raw.indexOf("?");
  return {
    route: index === -1 ? raw : raw.slice(0, index),
    params: new URLSearchParams(index === -1 ? "" : raw.slice(index + 1)),
  };
}

/** One query-string value in the hash, so refresh and shared links keep the view. */
export function useHashParam(key: string, fallback: string, enabled = true): [string, (value: string) => void] {
  const read = useCallback(() => {
    if (!enabled) {
      return fallback;
    }
    return hashParts().params.get(key) ?? fallback;
  }, [enabled, key, fallback]);

  const [value, setValue] = useState(read);

  useEffect(() => {
    function onChange() {
      setValue(read());
    }
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, [read]);

  const update = useCallback(
    (next: string) => {
      setValue(next);
      if (!enabled) {
        return;
      }
      const { route, params } = hashParts();
      if (next === fallback) {
        params.delete(key);
      } else {
        params.set(key, next);
      }
      const query = params.toString();
      // Replace, not push: typing in a search box must not flood history.
      window.history.replaceState(null, "", `#${route}${query ? `?${query}` : ""}`);
    },
    [enabled, key, fallback],
  );

  return [value, update];
}
