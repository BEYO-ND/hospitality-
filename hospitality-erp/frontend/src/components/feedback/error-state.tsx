import { AlertTriangle } from "lucide-react";
import { errorHint } from "../../lib/error-copy";
import { CopyButton } from "../ui/copy-button";
import { Button } from "../ui/button";
import { t } from "../../i18n/messages";

interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
  /** Correlation id from the API response, offered to support. */
  requestId?: string;
}

export function ErrorState({ message, onRetry, requestId }: ErrorStateProps) {
  const hint = errorHint(message);
  return (
    <div
      role="alert"
      className="grid justify-items-center gap-3 rounded-card border border-danger/25 bg-danger/5 px-6 py-10 text-center"
    >
      <span className="grid h-11 w-11 place-items-center rounded-full bg-danger/10 text-danger">
        <AlertTriangle size={18} aria-hidden="true" />
      </span>
      <div className="grid gap-1">
        <p className="font-medium text-ink">{t("ui.somethingWrong")}</p>
        <p className="max-w-md break-words text-sm text-muted">{message}</p>
        {hint && <p className="max-w-md text-xs text-muted/90">{hint}</p>}
      </div>
      {(onRetry || requestId) && (
        <div className="flex flex-wrap items-center justify-center gap-2">
          {onRetry && (
            <Button variant="secondary" onClick={onRetry}>
              {t("ui.tryAgain")}
            </Button>
          )}
          {requestId && (
            <span className="flex items-center gap-1 rounded-full bg-surface px-2.5 py-1 font-mono text-[11px] text-muted ring-1 ring-inset ring-line">
              req {requestId}
              <CopyButton value={`${message}\nrequest-id: ${requestId}`} label="error details" />
            </span>
          )}
        </div>
      )}
    </div>
  );
}
