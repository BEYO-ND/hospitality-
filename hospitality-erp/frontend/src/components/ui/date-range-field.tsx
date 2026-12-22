import { dateRangePreset, type DateRangePreset } from "../../lib/dates";
import { t } from "../../i18n/messages";
import { Button } from "./button";
import { Input } from "./input";
import { SubmitButton } from "./submit-button";

interface Props {
  value: { start: string; end: string };
  onChange: (range: { start: string; end: string }) => void;
  /** Called with the range to apply - on preset click or Apply / Enter. */
  onSubmit?: (range: { start: string; end: string }) => void;
  presets?: DateRangePreset[];
  /** Disables Apply and shows progress while the report reloads. */
  pending?: boolean;
}

const PRESET_LABELS: Record<DateRangePreset, string> = {
  today: t("ui.today"),
  "7d": t("ui.last7"),
  "30d": t("ui.last30"),
  month: t("ui.thisMonth"),
};

/**
 * Date range with quick presets. Presets apply immediately; the native date
 * inputs support keyboard entry and Enter applies the range.
 */
export function DateRangeField({
  value,
  onChange,
  onSubmit,
  presets = ["today", "7d", "30d", "month"],
  pending = false,
}: Props) {
  return (
    <form
      className="flex flex-wrap items-end gap-3 rounded-card border border-line bg-surface p-4 shadow-card"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit?.(value);
      }}
    >
      <div className="flex flex-wrap gap-1.5">
        {presets.map((preset) => (
          <Button
            key={preset}
            type="button"
            variant="secondary"
            className="min-h-11 px-3 text-xs sm:min-h-8"
            onClick={() => {
              const range = dateRangePreset(preset);
              onChange(range);
              onSubmit?.(range);
            }}
          >
            {PRESET_LABELS[preset]}
          </Button>
        ))}
      </div>
      <label className="grid gap-1 text-sm font-medium">
        {t("ui.start")}
        <Input
          type="date"
          value={value.start}
          onChange={(event) => onChange({ ...value, start: event.target.value })}
        />
      </label>
      <label className="grid gap-1 text-sm font-medium">
        {t("ui.end")}
        <Input type="date" value={value.end} onChange={(event) => onChange({ ...value, end: event.target.value })} />
      </label>
      {onSubmit && (
        <SubmitButton type="submit" pending={pending}>
          {t("ui.apply")}
        </SubmitButton>
      )}
    </form>
  );
}
