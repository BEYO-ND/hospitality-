import { Plus, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "./button";
import { Input } from "./input";
import { t } from "../../i18n/messages";

type FieldType = "text" | "number" | "boolean" | "list";

interface Field {
  id: string;
  key: string;
  type: FieldType;
  value: string;
}

function parseValue(type: FieldType, raw: string): unknown {
  if (type === "number") {
    if (raw.trim() === "") {
      throw new Error(t("settings.invalidNumber"));
    }
    const n = Number(raw);
    if (!Number.isFinite(n)) {
      throw new Error(t("settings.invalidNumber"));
    }
    return n;
  }
  if (type === "boolean") {
    return raw === "true";
  }
  if (type === "list") {
    return raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
  }
  return raw;
}

function inferField(key: string, value: unknown): Field {
  if (typeof value === "boolean") {
    return { id: key, key, type: "boolean", value: value ? "true" : "false" };
  }
  if (typeof value === "number") {
    return { id: key, key, type: "number", value: String(value) };
  }
  if (Array.isArray(value)) {
    return { id: key, key, type: "list", value: value.join(", ") };
  }
  return { id: key, key, type: "text", value: value == null ? "" : String(value) };
}

function fieldsFromObject(value: unknown): Field[] {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return [];
  }
  return Object.entries(value as Record<string, unknown>).map(([key, val]) => inferField(key, val));
}

function parseJsonFields(fields: Field[]): Record<string, unknown> {
  const result: Record<string, unknown> = {};
  for (const field of fields) {
    if (!field.key.trim()) {
      throw new Error(t("settings.missingKey"));
    }
    result[field.key.trim()] = parseValue(field.type, field.value);
  }
  return result;
}

interface Props {
  value: unknown;
  onChange: (value: Record<string, unknown>, valid: boolean) => void;
}

/** Guided key/value editor for tenant settings — no raw JSON required. */
export function SettingEditor({ value, onChange }: Props) {
  const [fields, setFields] = useState<Field[]>(() => fieldsFromObject(value));
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setFields(fieldsFromObject(value));
    setError(null);
  }, [value]);

  const update = (next: Field[]) => {
    setFields(next);
    try {
      onChange(parseJsonFields(next), true);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("settings.invalidValue"));
      onChange({}, false);
    }
  };

  return (
    <div className="grid gap-2">
      {fields.map((field, index) => (
        <div key={field.id} className="flex flex-wrap items-center gap-2 rounded-control border border-line p-2">
          <Input
            aria-label={t("settings.fieldName")}
            placeholder={t("settings.fieldName")}
            className="w-40"
            value={field.key}
            onChange={(e) => update(fields.map((f, i) => (i === index ? { ...f, key: e.target.value } : f)))}
          />
          <select
            aria-label={t("settings.fieldType")}
            className="rounded-control border border-line bg-surface px-2 py-2 text-xs text-ink"
            value={field.type}
            onChange={(e) => {
              const type = e.target.value as FieldType;
              update(
                fields.map((f, i) => (i === index ? { ...f, type, value: type === "boolean" ? "false" : "" } : f)),
              );
            }}
          >
            <option value="text">{t("settings.typeText")}</option>
            <option value="number">{t("settings.typeNumber")}</option>
            <option value="boolean">{t("settings.typeBoolean")}</option>
            <option value="list">{t("settings.typeList")}</option>
          </select>
          {field.type === "boolean" ? (
            <select
              aria-label={t("settings.fieldValue")}
              className="min-w-[6rem] flex-1 rounded-control border border-line bg-surface px-2 py-2 text-xs text-ink"
              value={field.value}
              onChange={(e) => update(fields.map((f, i) => (i === index ? { ...f, value: e.target.value } : f)))}
            >
              <option value="true">true</option>
              <option value="false">false</option>
            </select>
          ) : (
            <Input
              aria-label={t("settings.fieldValue")}
              placeholder={field.type === "list" ? t("settings.listHint") : t("settings.fieldValue")}
              className="min-w-[8rem] flex-1"
              value={field.value}
              onChange={(e) => update(fields.map((f, i) => (i === index ? { ...f, value: e.target.value } : f)))}
            />
          )}
          <Button
            type="button"
            variant="ghost"
            className="px-3"
            aria-label={t("settings.removeField")}
            onClick={() => update(fields.filter((_, i) => i !== index))}
          >
            <Trash2 size={14} />
          </Button>
        </div>
      ))}
      <Button
        type="button"
        variant="secondary"
        className="w-fit"
        onClick={() => update([...fields, { id: `f-${Date.now()}`, key: "", type: "text", value: "" }])}
      >
        <Plus size={14} />
        {t("settings.addField")}
      </Button>
      {error && (
        <p role="alert" className="text-xs text-danger">
          {error}
        </p>
      )}
    </div>
  );
}
