import { useEffect, useRef, useState } from "react";

const THRESHOLD = 70;

/**
 * Pull-to-refresh for touch devices. Returns the current pull distance (px)
 * so callers can render an indicator; `onRefresh` fires when released past
 * the threshold while the page is at the top.
 */
export function usePullToRefresh(onRefresh: () => void): number {
  const [pull, setPull] = useState(0);
  const pullRef = useRef(0);
  const startY = useRef<number | null>(null);
  const onRefreshRef = useRef(onRefresh);
  onRefreshRef.current = onRefresh;

  useEffect(() => {
    function onStart(event: TouchEvent) {
      if (window.scrollY <= 0) {
        startY.current = event.touches[0]?.clientY ?? null;
      }
    }
    function onMove(event: TouchEvent) {
      if (startY.current === null) {
        return;
      }
      const delta = (event.touches[0]?.clientY ?? startY.current) - startY.current;
      if (delta > 0 && window.scrollY <= 0) {
        const next = Math.min(90, delta * 0.5);
        pullRef.current = next;
        setPull(next);
      }
    }
    function onEnd() {
      if (pullRef.current >= THRESHOLD) {
        onRefreshRef.current();
      }
      startY.current = null;
      pullRef.current = 0;
      setPull(0);
    }
    window.addEventListener("touchstart", onStart, { passive: true });
    window.addEventListener("touchmove", onMove, { passive: true });
    window.addEventListener("touchend", onEnd);
    return () => {
      window.removeEventListener("touchstart", onStart);
      window.removeEventListener("touchmove", onMove);
      window.removeEventListener("touchend", onEnd);
    };
  }, []);

  return pull;
}
