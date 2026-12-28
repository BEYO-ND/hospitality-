import { useEffect, useState } from "react";

/**
 * Print flow for a dedicated print layout: set `printing`, render the section,
 * then the browser's print dialog opens and the section unmounts afterwards.
 */
export function usePrint(): { printing: boolean; print: () => void; close: () => void } {
  const [printing, setPrinting] = useState(false);

  useEffect(() => {
    if (!printing) {
      return;
    }
    const timeout = setTimeout(() => window.print(), 50);
    const done = () => setPrinting(false);
    window.addEventListener("afterprint", done);
    return () => {
      clearTimeout(timeout);
      window.removeEventListener("afterprint", done);
    };
  }, [printing]);

  return { printing, print: () => setPrinting(true), close: () => setPrinting(false) };
}
