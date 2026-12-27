import { Check, Loader2 } from "lucide-react";
import { t } from "../../i18n/messages";
import { ICON } from "../../lib/icons";
import { Button } from "./button";

interface Props extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  /** Shows a spinner and blocks further submits. */
  pending?: boolean;
  /** Shows a check mark once the submit succeeded. */
  success?: boolean;
  children: React.ReactNode;
}

/** Submit button that morphs through idle -> pending -> success. */
export function SubmitButton({ pending = false, success = false, children, disabled, ...props }: Props) {
  return (
    <>
      <Button {...props} disabled={disabled || pending || success} aria-busy={pending || success}>
        <span className="flex items-center gap-2">
          {success ? (
            <Check size={ICON.sm} aria-hidden="true" className="animate-scale-in motion-reduce:animate-none" />
          ) : pending ? (
            <Loader2 size={ICON.sm} aria-hidden="true" className="animate-spin" />
          ) : null}
          {children}
        </span>
      </Button>
      {(pending || success) && (
        <span role="status" className="sr-only">
          {pending ? t("ui.saving") : t("ui.saved")}
        </span>
      )}
    </>
  );
}
