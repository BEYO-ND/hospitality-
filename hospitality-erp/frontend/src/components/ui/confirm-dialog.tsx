import { AlertTriangle } from "lucide-react";
import { t } from "../../i18n/messages";
import { Button } from "./button";
import { Modal } from "./modal";

interface Props {
  open: boolean;
  title: string;
  description?: string;
  confirmLabel?: string;
  cancelLabel?: string;
  confirmVariant?: "default" | "danger";
  busy?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel,
  cancelLabel,
  confirmVariant = "default",
  busy = false,
  onConfirm,
  onCancel,
}: Props) {
  const danger = confirmVariant === "danger";
  return (
    <Modal
      open={open}
      onClose={onCancel}
      title={title}
      footer={
        <>
          <Button variant="secondary" onClick={onCancel} disabled={busy}>
            {cancelLabel ?? t("common.cancel")}
          </Button>
          <Button variant={confirmVariant} onClick={onConfirm} disabled={busy}>
            {busy ? t("ui.working") : (confirmLabel ?? t("ui.confirm"))}
          </Button>
        </>
      }
    >
      {description && (
        <p className={danger ? "flex items-start gap-2 text-danger" : undefined}>
          {danger && <AlertTriangle size={16} aria-hidden="true" className="mt-0.5 shrink-0" />}
          <span>{description}</span>
        </p>
      )}
    </Modal>
  );
}
