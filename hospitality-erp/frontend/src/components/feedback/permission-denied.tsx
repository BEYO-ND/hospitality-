import { Lock } from "lucide-react";
import { Button } from "../ui/button";
import { t } from "../../i18n/messages";

interface Props {
  onHome: () => void;
  onRetry?: () => void;
}

export function PermissionDenied({ onHome, onRetry }: Props) {
  return (
    <div className="grid justify-items-center gap-3 py-20 text-center">
      <p
        aria-hidden="true"
        className="select-none font-display text-7xl font-semibold leading-none tracking-tight text-brand/30"
      >
        403
      </p>
      <p className="type-title text-ink">{t("ui.noAccess")}</p>
      <p className="flex max-w-md items-center gap-1.5 text-sm text-muted">
        <Lock size={14} aria-hidden="true" />
        {t("ui.noAccessDesc")}
      </p>
      <div className="mt-1 flex flex-wrap justify-center gap-2">
        {onRetry && (
          <Button variant="secondary" onClick={onRetry}>
            {t("notifications.retry")}
          </Button>
        )}
        <Button onClick={onHome}>{t("ui.goHome")}</Button>
      </div>
    </div>
  );
}
