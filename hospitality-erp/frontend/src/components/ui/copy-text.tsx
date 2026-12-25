import { Check, Copy } from "lucide-react";
import { useState } from "react";
import { toast } from "./toast";
import { cn } from "../../lib/utils";
import { t } from "../../i18n/messages";

interface Props {
  value: string;
  label?: string;
  className?: string;
  mono?: boolean;
}

export function CopyText({ value, label, className, mono = true }: Props) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      toast(t("common.copied"), "success");
      window.setTimeout(() => setCopied(false), 1200);
    } catch {
      toast(t("common.copyFailed"), "error");
    }
  }

  return (
    <span className={cn("inline-flex items-center gap-1.5", className)}>
      <span className={cn(mono && "font-mono", "truncate")}>{label ?? value}</span>
      <button
        type="button"
        onClick={() => void copy()}
        aria-label={t("common.copyValue", { value: label ?? value })}
        title={t("common.copy")}
        className="inline-grid h-6 w-6 shrink-0 place-items-center rounded-md text-muted transition-colors hover:bg-brand-soft/60 hover:text-brand-strong focus-visible:bg-brand-soft/60"
      >
        {copied ? <Check size={13} aria-hidden="true" /> : <Copy size={13} aria-hidden="true" />}
      </button>
    </span>
  );
}
