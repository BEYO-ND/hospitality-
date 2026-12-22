import { AlertCircle } from "lucide-react";
import { errorMessage } from "../../lib/error-copy";
import { ICON } from "../../lib/icons";
import { cn } from "../../lib/utils";
import { t } from "../../i18n/messages";
import { Button } from "../ui/button";

interface Props {
  error: unknown;
  onRetry?: () => void;
  className?: string;
}

/** One-line, readable error with an optional retry action. */
export function InlineError({ error, onRetry, className }: Props) {
  return (
    <div role="alert" className={cn("flex flex-wrap items-center gap-2 text-sm text-danger", className)}>
      <AlertCircle size={ICON.sm} aria-hidden="true" />
      <span className="min-w-0 break-words">{errorMessage(error)}</span>
      {onRetry && (
        <Button variant="ghost" className="text-danger" onClick={onRetry}>
          {t("ui.tryAgain")}
        </Button>
      )}
    </div>
  );
}
