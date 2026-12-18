import { Check, Copy } from "lucide-react";
import { useState } from "react";

interface Props {
  value: string;
  label?: string;
}

/** Copy-to-clipboard for ids and codes, with a short confirmation state. */
export function CopyButton({ value, label = "value" }: Props) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    if (!navigator.clipboard) {
      return;
    }
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  }

  return (
    <button
      type="button"
      aria-label={copied ? "Copied" : `Copy ${label}`}
      onClick={copy}
      className="rounded p-1 text-muted hover:bg-canvas hover:text-ink"
    >
      {copied ? <Check size={12} aria-hidden="true" /> : <Copy size={12} aria-hidden="true" />}
    </button>
  );
}
