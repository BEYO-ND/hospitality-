import { Code2, GraduationCap, Mail, Phone, Sparkles } from "lucide-react";
import { BrandMark } from "./brand";
import { Modal } from "../ui/modal";
import { ICON } from "../../lib/icons";
import { t } from "../../i18n/messages";

interface Props {
  open: boolean;
  onClose: () => void;
}

export function AboutDialog({ open, onClose }: Props) {
  return (
    <Modal open={open} onClose={onClose} title={t("about.title")}>
      <div className="grid gap-5">
        <div className="flex items-center gap-3 rounded-card bg-canvas p-4">
          <BrandMark size="lg" />
          <div>
            <p className="font-display text-lg font-semibold text-ink">{t("about.productName")}</p>
            <p className="text-xs text-muted">{t("about.productLabel")}</p>
          </div>
        </div>

        <p className="leading-relaxed text-muted">{t("about.productDescription")}</p>

        <section className="rounded-card border border-line p-4">
          <div className="mb-3 flex items-center gap-2 text-brand-strong">
            <Sparkles size={ICON.md} aria-hidden="true" />
            <h3 className="text-sm font-semibold">{t("about.createdBy")}</h3>
          </div>
          <p className="font-semibold text-ink">{t("about.company")}</p>
          <p className="mt-1 text-sm text-muted">{t("about.creator")}</p>
          <p className="mt-1 flex items-center gap-2 text-sm text-muted">
            <GraduationCap size={ICON.sm} aria-hidden="true" />
            {t("about.qualification")}
          </p>
          <div className="mt-4 grid gap-2 border-t border-line pt-3 sm:grid-cols-2">
            <a
              href={`mailto:${t("about.email")}`}
              className="inline-flex min-h-11 min-w-0 items-center gap-2 text-sm text-brand-strong underline-offset-2 hover:underline"
            >
              <Mail size={ICON.sm} aria-hidden="true" />
              <span className="truncate">{t("about.email")}</span>
            </a>
            <a
              href={`tel:${t("about.phoneRaw")}`}
              className="inline-flex min-h-11 items-center gap-2 text-sm text-brand-strong underline-offset-2 hover:underline"
            >
              <Phone size={ICON.sm} aria-hidden="true" />
              {t("about.phone")}
            </a>
          </div>
        </section>

        <p className="flex items-start gap-2 text-xs text-muted">
          <Code2 size={ICON.sm} className="mt-0.5 shrink-0" aria-hidden="true" />
          {t("about.footer")}
        </p>
      </div>
    </Modal>
  );
}
