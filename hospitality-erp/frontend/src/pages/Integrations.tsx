import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy, Globe, KeyRound, Link2, PlugZap, Plus, RefreshCw, ShieldCheck } from "lucide-react";
import { useState } from "react";
import {
  createChannelMapping,
  createWebsiteConnection,
  listAccommodationCategories,
  listAccommodationUnits,
  listChannelMappings,
  listChannelSyncJobs,
  listProperties,
  listWebsiteConnections,
  processChannelSyncJobs,
  rotateWebsiteConnectionKey,
  updateWebsiteConnection,
  type WebsiteConnectionRow,
} from "../api";
import { PageHeader, Section } from "../components/layout/page";
import { Button } from "../components/ui/button";
import { DataTable } from "../components/ui/data-table";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Modal } from "../components/ui/modal";
import { Select } from "../components/ui/select";
import { StatusBadge } from "../components/ui/badge";
import { toast } from "../components/ui/toast";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";
import { EmptyState } from "../components/feedback/empty-state";
import { ErrorState } from "../components/feedback/error-state";
import { Skeleton } from "../components/ui/skeleton";
import { formatDateTime } from "../lib/format";
import { t } from "../i18n/messages";

interface Props {
  token: string;
}

const emptyForm = {
  property_id: "",
  name: "",
  website_domain: "",
  allowed_origins: "",
  booking_mode: "request_to_book" as const,
  currency_code: "LKR",
  deposit_type: "percent",
  deposit_value: "0",
  hold_hours: "24",
  hold_inventory_on_request: "false",
  require_deposit_on_approval: "false",
  base_nightly_rate: "",
};

export function Integrations({ token }: Props) {
  const queryClient = useQueryClient();
  const [createOpen, setCreateOpen] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const [revealedKey, setRevealedKey] = useState<{ name: string; key: string } | null>(null);
  const [mapForm, setMapForm] = useState({ property_id: "", provider: "agoda", local_entity_type: "accommodation_unit", local_entity_id: "", external_entity_type: "room_type", external_entity_id: "", external_entity_name: "" });

  useUnsavedChanges(
    (createOpen && (
      !!form.property_id ||
      !!form.name ||
      !!form.website_domain ||
      !!form.allowed_origins ||
      !!form.base_nightly_rate
    )) ||
      !!mapForm.local_entity_id ||
      !!mapForm.external_entity_id ||
      !!mapForm.external_entity_name,
  );

  const properties = useQuery({ queryKey: ["properties"], queryFn: () => listProperties(token) });
  const connections = useQuery({ queryKey: ["website-connections"], queryFn: () => listWebsiteConnections(token) });
  const syncJobs = useQuery({ queryKey: ["channel-sync-jobs"], queryFn: () => listChannelSyncJobs(token) });
  const mappings = useQuery({ queryKey: ["channel-mappings"], queryFn: () => listChannelMappings(token) });
  const units = useQuery({ queryKey: ["accommodation-units"], queryFn: () => listAccommodationUnits(token) });
  const categories = useQuery({ queryKey: ["accommodation-categories"], queryFn: () => listAccommodationCategories(token) });

  const createMap = useMutation({
    mutationFn: () => createChannelMapping(token, { ...mapForm }),
    onSuccess: () => {
      toast(t("integrations.mappingSaved"), "success");
      setMapForm((m) => ({ ...m, local_entity_id: "", external_entity_id: "", external_entity_name: "" }));
      void queryClient.invalidateQueries({ queryKey: ["channel-mappings"] });
    },
    onError: (err: Error) => toast(err.message, "error"),
  });

  const processJobs = useMutation({
    mutationFn: () => processChannelSyncJobs(token),
    onSuccess: () => {
      toast(t("integrations.jobsProcessed"), "success");
      void queryClient.invalidateQueries({ queryKey: ["channel-sync-jobs"] });
    },
    onError: (err: Error) => toast(err.message, "error"),
  });

  const create = useMutation({
    mutationFn: async () => {
      const config = {
        currency_code: form.currency_code || "LKR",
        deposit_type: form.deposit_type,
        deposit_value: form.deposit_value || "0",
        hold_hours: Number(form.hold_hours || "24"),
        hold_inventory_on_request: form.hold_inventory_on_request === "true",
        require_deposit_on_approval: form.require_deposit_on_approval === "true",
        ...(form.base_nightly_rate ? { base_nightly_rate: form.base_nightly_rate } : {}),
      };
      return createWebsiteConnection(token, {
        property_id: form.property_id,
        name: form.name,
        website_domain: form.website_domain || undefined,
        allowed_origins: form.allowed_origins.split(",").map((s) => s.trim()).filter(Boolean),
        booking_mode: form.booking_mode,
        config,
      });
    },
    onSuccess: (row) => {
      toast(t("integrations.created"), "success");
      setCreateOpen(false);
      setForm(emptyForm);
      if (row.api_key) setRevealedKey({ name: row.name, key: row.api_key });
      void queryClient.invalidateQueries({ queryKey: ["website-connections"] });
    },
    onError: (err: Error) => toast(err.message, "error"),
  });

  const rotate = useMutation({
    mutationFn: (id: string) => rotateWebsiteConnectionKey(token, id),
    onSuccess: (row) => {
      toast(t("integrations.keyRotated"), "success");
      if (row.api_key) setRevealedKey({ name: row.name, key: row.api_key });
      void queryClient.invalidateQueries({ queryKey: ["website-connections"] });
    },
    onError: (err: Error) => toast(err.message, "error"),
  });

  const toggleStatus = useMutation({
    mutationFn: (row: WebsiteConnectionRow) => updateWebsiteConnection(token, row.id, { status: row.status === "active" ? "disabled" : "active" }),
    onSuccess: () => {
      toast(t("integrations.updated"), "success");
      void queryClient.invalidateQueries({ queryKey: ["website-connections"] });
    },
    onError: (err: Error) => toast(err.message, "error"),
  });

  const propertyOptions = (properties.data ?? []).map((p) => ({ value: p.id, label: `${p.code} - ${p.name}` }));

  return (
    <div className="grid gap-6">
      <PageHeader
        title={t("integrations.title")}
        subtitle={t("integrations.subtitle")}
        actions={
          <div className="flex flex-wrap gap-2">
            <a href="#reservations?tab=website-requests" className="inline-flex min-h-11 items-center justify-center rounded-full border border-line bg-surface px-4 py-2 text-[13px] font-semibold text-ink hover:border-brand/40 hover:bg-brand-soft/50">{t("integrations.openRequests")}</a>
            <Button onClick={() => setCreateOpen(true)}>
              <Plus size={15} aria-hidden="true" />
              {t("integrations.addConnection")}
            </Button>
          </div>
        }
      />

      {revealedKey && (
        <div className="rounded-card border border-brand/30 bg-brand-soft/40 p-4 shadow-card">
          <div className="flex items-start gap-3">
            <div className="mt-0.5 rounded-control bg-surface p-2 text-brand-strong ring-1 ring-brand/20">
              <KeyRound size={16} aria-hidden="true" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-ink">{t("integrations.newKeyTitle")}</p>
              <p className="mt-1 text-sm text-muted">
                {t("integrations.newKeyBody", { name: revealedKey.name })}
              </p>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <code className="max-w-full break-all rounded-control border border-line bg-surface px-3 py-2 text-sm text-ink">{revealedKey.key}</code>
                <Button
                  variant="secondary"
                  onClick={async () => {
                    await navigator.clipboard.writeText(revealedKey.key);
                    toast(t("integrations.keyCopied"), "success");
                  }}
                >
                  <Copy size={14} aria-hidden="true" />
                  {t("integrations.copyKey")}
                </Button>
                <Button variant="ghost" onClick={() => setRevealedKey(null)}>{t("integrations.dismiss")}</Button>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-3">
        <InfoCard icon={<Globe size={16} />} title={t("integrations.info.website.title")} text={t("integrations.info.website.text")} />
        <InfoCard icon={<ShieldCheck size={16} />} title={t("integrations.info.secure.title")} text={t("integrations.info.secure.text")} />
        <InfoCard icon={<PlugZap size={16} />} title={t("integrations.info.channel.title")} text={t("integrations.info.channel.text")} />
      </div>

      <Section title={t("integrations.connections")} actions={<span className="type-caption text-muted">{(connections.data?.length ?? 0) === 1 ? t("integrations.connectionsCount.one", { count: connections.data?.length ?? 0 }) : t("integrations.connectionsCount.other", { count: connections.data?.length ?? 0 })}</span>}>
        {connections.isLoading ? (
          <div className="space-y-2">{[1, 2, 3].map((i) => <Skeleton key={i} className="h-12 w-full" />)}</div>
        ) : connections.error ? (
          <ErrorState message={connections.error.message} onRetry={() => void connections.refetch()} />
        ) : (connections.data?.length ?? 0) === 0 ? (
          <EmptyState title={t("integrations.noConnectionsTitle")} description={t("integrations.noConnectionsDescription")} action={<Button onClick={() => setCreateOpen(true)}><Plus size={14} /> {t("integrations.addConnectionCta")}</Button>} />
        ) : (
          <DataTable<WebsiteConnectionRow>
            storageKey="integrations-connections"
            rows={connections.data ?? []}
            rowKey={(r) => r.id}
            columns={[
              { key: "property", header: t("integrations.col.property"), render: (r) => <div className="min-w-0"><p className="font-medium text-ink">{r.property_name || t("integrations.localProperty")}</p><p className="text-xs text-muted">{r.name}</p></div> },
              { key: "domain", header: t("integrations.col.origin"), render: (r) => <div className="text-sm text-muted"><p>{r.website_domain || "—"}</p>{r.allowed_origins?.length ? <p className="text-xs">{r.allowed_origins.length === 1 ? t("integrations.allowedOrigins.one", { count: r.allowed_origins.length }) : t("integrations.allowedOrigins.other", { count: r.allowed_origins.length })}</p> : <p className="text-xs">{t("integrations.noOrigin")}</p>}</div> },
              { key: "mode", header: t("integrations.col.mode"), render: (r) => <span className="inline-flex rounded-full bg-canvas px-2.5 py-1 text-xs font-medium text-ink ring-1 ring-line">{labelMode(r.booking_mode)}</span> },
              { key: "status", header: t("integrations.col.status"), render: (r) => <StatusBadge status={r.status} /> },
              { key: "key", header: t("integrations.col.apiKey"), render: (r) => <span className="font-mono text-xs text-muted">{r.api_key_prefix}••••</span> },
              { key: "last", header: t("integrations.col.lastUsed"), render: (r) => <span className="text-sm text-muted">{r.last_used_at ? formatDateTime(r.last_used_at) : t("integrations.never")}</span> },
              { key: "actions", header: "", render: (r) => (
                <div className="flex items-center justify-end gap-1">
                  <Button variant="ghost" className="text-xs" onClick={() => rotate.mutate(r.id)} disabled={rotate.isPending}><RefreshCw size={13} /> {t("integrations.rotateKey")}</Button>
                  <Button variant="ghost" className="text-xs" onClick={() => toggleStatus.mutate(r)} disabled={toggleStatus.isPending}>{r.status === "active" ? t("integrations.disable") : t("integrations.enable")}</Button>
                </div>
              ) },
            ]}
          />
        )}
      </Section>
      <Section title={t("integrations.mappings")} actions={<span className="type-caption text-muted">{t("integrations.mappingsSubtitle")}</span>}>
        <div className="grid gap-4">
          <div className="rounded-control border border-line bg-canvas/60 p-4">
            <p className="text-sm font-medium text-ink">{t("integrations.addMapping")}</p>
            <p className="mt-1 text-xs text-muted">{t("integrations.addMappingHint")}</p>
            <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
              <Field label={t("integrations.field.property")}><Select value={mapForm.property_id} onChange={(e) => setMapForm({ ...mapForm, property_id: e.target.value })}><option value="">{t("integrations.selectProperty")}</option>{propertyOptions.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}</Select></Field>
              <Field label={t("integrations.field.provider")}><Select value={mapForm.provider} onChange={(e) => setMapForm({ ...mapForm, provider: e.target.value })}><option value="agoda">Agoda</option><option value="booking_com">Booking.com</option><option value="expedia">Expedia</option><option value="airbnb">Airbnb</option><option value="channex">Channex</option><option value="ical">iCal</option><option value="direct_website">Direct website</option></Select></Field>
              <Field label={t("integrations.field.localEntityType")}><Select value={mapForm.local_entity_type} onChange={(e) => setMapForm({ ...mapForm, local_entity_type: e.target.value, local_entity_id: "" })}><option value="accommodation_unit">{t("integrations.localUnit")}</option><option value="accommodation_category">{t("integrations.localCategory")}</option><option value="property">{t("integrations.localProperty")}</option></Select></Field>
              <Field label={t("integrations.field.localEntity")}>
                <Select value={mapForm.local_entity_id} onChange={(e) => setMapForm({ ...mapForm, local_entity_id: e.target.value })}>
                  <option value="">{t("integrations.selectLocalEntity")}</option>
                  {mapForm.local_entity_type === "property" && (properties.data ?? []).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                  {mapForm.local_entity_type === "accommodation_unit" && (units.data ?? []).filter((u) => !mapForm.property_id || u.property_id === mapForm.property_id).map((u) => <option key={u.id} value={u.id}>{u.name || u.code}</option>)}
                  {mapForm.local_entity_type === "accommodation_category" && (categories.data ?? []).filter((c) => !mapForm.property_id || c.property_id === mapForm.property_id).map((c) => <option key={c.id} value={c.id}>{c.name || c.code}</option>)}
                </Select>
              </Field>
              <Field label={t("integrations.field.externalEntityType")}><Input value={mapForm.external_entity_type} onChange={(e) => setMapForm({ ...mapForm, external_entity_type: e.target.value })} placeholder={t("integrations.externalTypePlaceholder")} /></Field>
              <Field label={t("integrations.field.externalEntityId")}><Input value={mapForm.external_entity_id} onChange={(e) => setMapForm({ ...mapForm, external_entity_id: e.target.value })} placeholder={t("integrations.externalIdPlaceholder")} /></Field>
            </div>
            <div className="mt-4 flex justify-end">
              <Button onClick={() => createMap.mutate()} disabled={createMap.isPending || !mapForm.property_id || !mapForm.local_entity_id || !mapForm.external_entity_id}>
                {createMap.isPending ? t("integrations.saving") : t("integrations.saveMapping")}
              </Button>
            </div>
          </div>

          {mappings.isLoading ? (
            <div className="space-y-2">{[1, 2].map((i) => <Skeleton key={i} className="h-10 w-full" />)}</div>
          ) : mappings.error ? (
            <ErrorState message={mappings.error.message} onRetry={() => void mappings.refetch()} />
          ) : (mappings.data?.length ?? 0) > 0 ? (
            <DataTable
              storageKey="integrations-mappings"
              rows={mappings.data ?? []}
              rowKey={(r) => r.id}
              columns={[
                { key: "provider", header: t("integrations.col.provider"), render: (r) => <span className="font-medium text-ink capitalize">{String(r.provider).replaceAll("_", " ")}</span> },
                { key: "local", header: t("integrations.col.local"), render: (r) => {
                  const localId = String(r.local_entity_id);
                  const name =
                    r.local_entity_type === "property" ? (properties.data ?? []).find((p) => p.id === localId)?.name :
                    r.local_entity_type === "accommodation_unit" ? (units.data ?? []).find((u) => u.id === localId)?.name || (units.data ?? []).find((u) => u.id === localId)?.code :
                    r.local_entity_type === "accommodation_category" ? (categories.data ?? []).find((c) => c.id === localId)?.name :
                    undefined;
                  return <span className="text-sm text-muted">{String(r.local_entity_type).replaceAll("_", " ")} · <span className="font-medium text-ink">{name || `ID ${localId.slice(0, 8)}`}</span></span>;
                } },
                { key: "external", header: t("integrations.col.external"), render: (r) => <span className="text-sm text-muted">{r.external_entity_type} · <span className="font-medium text-ink">{r.external_entity_id}</span></span> },
                { key: "dir", header: t("integrations.col.direction"), render: (r) => <span className="text-sm text-muted">{r.direction}</span> },
              ]}
            />
          ) : (
            <p className="text-sm text-muted">{t("integrations.noMappings")}</p>
          )}
        </div>
      </Section>

      <Section title={t("integrations.syncJobs")} actions={<Button variant="secondary" onClick={() => processJobs.mutate()} disabled={processJobs.isPending}><RefreshCw size={14} /> {t("integrations.processPending")}</Button>}>
        {syncJobs.isLoading ? (
          <div className="space-y-2">{[1, 2].map((i) => <Skeleton key={i} className="h-10 w-full" />)}</div>
        ) : syncJobs.error ? (
          <ErrorState message={syncJobs.error.message} onRetry={() => void syncJobs.refetch()} />
        ) : (syncJobs.data?.length ?? 0) === 0 ? (
          <EmptyState title={t("integrations.noJobsTitle")} description={t("integrations.noJobsDescription")} />
        ) : (
          <DataTable
            storageKey="integrations-sync-jobs"
            rows={(syncJobs.data ?? []).slice(0, 20)}
            rowKey={(r) => r.id}
            columns={[
              { key: "provider", header: t("integrations.col.provider"), render: (r) => <span className="text-sm font-medium text-ink capitalize">{r.provider.replaceAll("_", " ")}</span> },
              { key: "resource", header: t("integrations.col.resource"), render: (r) => <span className="text-sm text-muted">{r.resource_type}{r.resource_id ? ` · ${r.resource_id.slice(0, 8)}` : ""}</span> },
              { key: "dir", header: t("integrations.col.direction"), render: (r) => <span className="text-sm text-muted">{r.direction}</span> },
              { key: "status", header: t("integrations.col.status"), render: (r) => <StatusBadge status={r.status} /> },
              { key: "attempts", header: t("integrations.col.attempts"), render: (r) => <span className="text-sm text-muted">{r.attempts}</span> },
              { key: "err", header: t("integrations.col.lastError"), render: (r) => <span className="text-xs text-muted">{r.last_error || "—"}</span> },
            ]}
          />
        )}
      </Section>

      <Section title={t("integrations.howItWorks")} actions={null}>
        <div className="grid gap-3 md:grid-cols-3 text-sm">
          <StepCard icon={<Globe size={16} />} title={t("integrations.step1.title")} text={t("integrations.step1.text")} />
          <StepCard icon={<Link2 size={16} />} title={t("integrations.step2.title")} text={t("integrations.step2.text")} />
          <StepCard icon={<PlugZap size={16} />} title={t("integrations.step3.title")} text={t("integrations.step3.text")} />
        </div>
      </Section>

      <Modal open={createOpen} title={t("integrations.modal.title")} onClose={() => setCreateOpen(false)}>
        <div className="grid gap-5">
          <div className="grid gap-4">
            <Field label={t("integrations.field.property")}>
              <Select id="wc-property" value={form.property_id} onChange={(e) => setForm({ ...form, property_id: e.target.value })}>
                <option value="">{t("integrations.selectProperty")}</option>
                {propertyOptions.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </Select>
            </Field>
            <Field label={t("integrations.field.connectionName")}>
              <Input id="wc-name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Villa 123 Website" />
            </Field>
            <Field label={t("integrations.field.websiteDomain")}>
              <Input id="wc-domain" value={form.website_domain} onChange={(e) => setForm({ ...form, website_domain: e.target.value })} placeholder="https://villa123.lk" />
            </Field>
            <Field label={t("integrations.field.allowedOrigins")} hint={t("integrations.field.allowedOriginsHint")}>
              <Input id="wc-origins" value={form.allowed_origins} onChange={(e) => setForm({ ...form, allowed_origins: e.target.value })} placeholder="https://villa123.lk, https://www.villa123.lk" />
            </Field>
            <Field label={t("integrations.field.bookingMode")}>
              <Select id="wc-mode" value={form.booking_mode} onChange={(e) => setForm({ ...form, booking_mode: e.target.value as typeof form.booking_mode })}>
                <option value="request_to_book">{t("integrations.mode.request")}</option>
                <option value="instant_confirmation">{t("integrations.mode.instant")}</option>
                <option value="deposit_confirmation">{t("integrations.mode.deposit")}</option>
              </Select>
            </Field>
          </div>

          <div className="border-t border-line pt-4">
            <p className="text-sm font-medium text-ink">{t("integrations.pricingPolicy")}</p>
            <p className="mt-1 text-xs text-muted">{t("integrations.pricingPolicyHint")}</p>
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <Field label={t("integrations.field.currency")}><Input id="wc-currency" value={form.currency_code} onChange={(e) => setForm({ ...form, currency_code: e.target.value.toUpperCase() })} /></Field>
              <Field label={t("integrations.field.baseRate")} hint={t("integrations.field.baseRateHint")}><Input id="wc-rate" value={form.base_nightly_rate} onChange={(e) => setForm({ ...form, base_nightly_rate: e.target.value })} placeholder="25000" /></Field>
              <Field label={t("integrations.field.depositType")}><Select id="wc-deptype" value={form.deposit_type} onChange={(e) => setForm({ ...form, deposit_type: e.target.value })}><option value="percent">{t("integrations.deposit.percent")}</option><option value="fixed">{t("integrations.deposit.fixed")}</option></Select></Field>
              <Field label={t("integrations.field.depositValue")}><Input id="wc-depval" value={form.deposit_value} onChange={(e) => setForm({ ...form, deposit_value: e.target.value })} /></Field>
              <Field label={t("integrations.field.holdHours")}><Input id="wc-hold" type="number" min={1} value={form.hold_hours} onChange={(e) => setForm({ ...form, hold_hours: e.target.value })} /></Field>
              <Field label={t("integrations.field.holdInventory")}>
                <Select id="wc-holdinv" value={form.hold_inventory_on_request} onChange={(e) => setForm({ ...form, hold_inventory_on_request: e.target.value })}>
                  <option value="false">{t("integrations.hold.no")}</option>
                  <option value="true">{t("integrations.hold.yes")}</option>
                </Select>
              </Field>
            </div>
          </div>

          <div className="flex justify-end gap-2 border-t border-line pt-4">
            <Button variant="secondary" onClick={() => setCreateOpen(false)}>{t("common.cancel")}</Button>
            <Button onClick={() => create.mutate()} disabled={create.isPending || !form.property_id || !form.name.trim()}>
              {create.isPending ? t("integrations.creating") : t("integrations.create")}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

function labelMode(mode: WebsiteConnectionRow["booking_mode"]) {
  switch (mode) {
    case "request_to_book":
      return t("integrations.modeLabel.request");
    case "instant_confirmation":
      return t("integrations.modeLabel.instant");
    case "deposit_confirmation":
      return t("integrations.modeLabel.deposit");
  }
}

function InfoCard({ icon, title, text }: { icon: React.ReactNode; title: string; text: string }) {
  return (
    <div className="rounded-card border border-line bg-surface p-4 shadow-card">
      <div className="flex items-start gap-3">
        <div className="rounded-control bg-canvas p-2 text-muted ring-1 ring-line">{icon}</div>
        <div>
          <p className="text-sm font-semibold text-ink">{title}</p>
          <p className="mt-1 text-sm text-muted">{text}</p>
        </div>
      </div>
    </div>
  );
}

function StepCard({ icon, title, text }: { icon: React.ReactNode; title: string; text: string }) {
  return (
    <div className="rounded-card border border-line bg-canvas/50 p-4">
      <p className="flex items-center gap-2 font-medium text-ink">{icon} {title}</p>
      <p className="mt-2 text-muted">{text}</p>
    </div>
  );
}
