import { Compass } from "lucide-react";
import { Button } from "../ui/button";
import { t } from "../../i18n/messages";

interface Props {
  onHome: () => void;
}

export function NotFound({ onHome }: Props) {
  return (
    <div className="grid justify-items-center gap-3 py-20 text-center">
      <p
        aria-hidden="true"
        className="select-none font-display text-7xl font-semibold leading-none tracking-tight text-brand/30"
      >
        404
      </p>
      <p className="type-title text-ink">{t("ui.pageNotFound")}</p>
      <p className="flex max-w-md items-center gap-1.5 text-sm text-muted">
        <Compass size={14} aria-hidden="true" />
        {t("ui.pageNotFoundDesc")}
      </p>
      <Button className="mt-1" onClick={onHome}>
        {t("ui.goHome")}
      </Button>
    </div>
  );
}
