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
      toast("Mapping saved", "success");
      setMapForm((m) => ({ ...m, local_entity_id: "", external_entity_id: "", external_entity_name: "" }));
      void queryClient.invalidateQueries({ queryKey: ["channel-mappings"] });
    },
    onError: (err: Error) => toast(err.message, "error"),
  });

  const processJobs = useMutation({
    mutationFn: () => processChannelSyncJobs(token),
    onSuccess: () => {
      toast("Channel sync jobs processed", "success");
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
      toast("Website connection created", "success");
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
      toast("API key rotated", "success");
      if (row.api_key) setRevealedKey({ name: row.name, key: row.api_key });
      void queryClient.invalidateQueries({ queryKey: ["website-connections"] });
    },
    onError: (err: Error) => toast(err.message, "error"),
  });

  const toggleStatus = useMutation({
    mutationFn: (row: WebsiteConnectionRow) => updateWebsiteConnection(token, row.id, { status: row.status === "active" ? "disabled" : "active" }),
    onSuccess: () => {
      toast("Connection updated", "success");
      void queryClient.invalidateQueries({ queryKey: ["website-connections"] });
    },
    onError: (err: Error) => toast(err.message, "error"),
  });

  const propertyOptions = (properties.data ?? []).map((p) => ({ value: p.id, label: `${p.code} - ${p.name}` }));

  return (
    <div className="grid gap-6">
      <PageHeader
        title="Integrations"
        subtitle="Connect property websites and future channel APIs to Hospitality Plus with secure, tenant-scoped access."
        actions={
          <div className="flex flex-wrap gap-2">
            <a href="#reservations?tab=website-requests" className="inline-flex min-h-11 items-center justify-center rounded-full border border-line bg-surface px-4 py-2 text-[13px] font-semibold text-ink hover:border-brand/40 hover:bg-brand-soft/50">Open Website Requests</a>
            <Button onClick={() => setCreateOpen(true)}>
              <Plus size={15} aria-hidden="true" />
              Add website connection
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
              <p className="text-sm font-semibold text-ink">New API key (shown once)</p>
              <p className="mt-1 text-sm text-muted">
                Copy this key now for <span className="font-medium text-ink">{revealedKey.name}</span>. For security, it won’t be shown again.
              </p>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <code className="max-w-full break-all rounded-control border border-line bg-surface px-3 py-2 text-sm text-ink">{revealedKey.key}</code>
                <Button
                  variant="secondary"
                  onClick={async () => {
                    await navigator.clipboard.writeText(revealedKey.key);
                    toast("API key copied", "success");
                  }}
                >
                  <Copy size={14} aria-hidden="true" />
                  Copy key
                </Button>
                <Button variant="ghost" onClick={() => setRevealedKey(null)}>Dismiss</Button>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-3">
        <InfoCard icon={<Globe size={16} />} title="Website booking engine" text="Receive direct booking requests from your property website into PMS." />
        <InfoCard icon={<ShieldCheck size={16} />} title="Secure by design" text="Each connection uses a scoped API key, origin checks, and server-side validation." />
        <InfoCard icon={<PlugZap size={16} />} title="Channel-ready foundation" text="Mappings and sync jobs are ready for OTA/channel-manager adapters." />
      </div>

      <Section title="Website booking connections" actions={<span className="type-caption text-muted">{connections.data?.length ?? 0} connection{(connections.data?.length ?? 0) === 1 ? "" : "s"}</span>}>
        {connections.isLoading ? (
          <div className="space-y-2">{[1, 2, 3].map((i) => <Skeleton key={i} className="h-12 w-full" />)}</div>
        ) : connections.error ? (
          <ErrorState message={connections.error.message} onRetry={() => void connections.refetch()} />
        ) : (connections.data?.length ?? 0) === 0 ? (
          <EmptyState title="No website connections yet" description="Create a connection for a property website to receive reservation requests directly into Hospitality Plus." action={<Button onClick={() => setCreateOpen(true)}><Plus size={14} /> Add connection</Button>} />
        ) : (
          <DataTable<WebsiteConnectionRow>
            storageKey="integrations-connections"
            rows={connections.data ?? []}
            rowKey={(r) => r.id}
            columns={[
              { key: "property", header: "Property", render: (r) => <div className="min-w-0"><p className="font-medium text-ink">{r.property_name || "Property"}</p><p className="text-xs text-muted">{r.name}</p></div> },
              { key: "domain", header: "Website / Origin", render: (r) => <div className="text-sm text-muted"><p>{r.website_domain || "—"}</p>{r.allowed_origins?.length ? <p className="text-xs">{r.allowed_origins.length} allowed origin{r.allowed_origins.length === 1 ? "" : "s"}</p> : <p className="text-xs">No origin restriction</p>}</div> },
              { key: "mode", header: "Booking mode", render: (r) => <span className="inline-flex rounded-full bg-canvas px-2.5 py-1 text-xs font-medium text-ink ring-1 ring-line">{labelMode(r.booking_mode)}</span> },
              { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
              { key: "key", header: "API key", render: (r) => <span className="font-mono text-xs text-muted">{r.api_key_prefix}••••</span> },
              { key: "last", header: "Last used", render: (r) => <span className="text-sm text-muted">{r.last_used_at ? formatDateTime(r.last_used_at) : "Never"}</span> },
              { key: "actions", header: "", render: (r) => (
                <div className="flex items-center justify-end gap-1">
                  <Button variant="ghost" className="text-xs" onClick={() => rotate.mutate(r.id)} disabled={rotate.isPending}><RefreshCw size={13} /> Rotate key</Button>
                  <Button variant="ghost" className="text-xs" onClick={() => toggleStatus.mutate(r)} disabled={toggleStatus.isPending}>{r.status === "active" ? "Disable" : "Enable"}</Button>
                </div>
              ) },
            ]}
          />
        )}
      </Section>
      <Section title="Channel mappings" actions={<span className="type-caption text-muted">Provider-agnostic mapping foundation</span>}>
        <div className="grid gap-4">
          <div className="rounded-control border border-line bg-canvas/60 p-4">
            <p className="text-sm font-medium text-ink">Add mapping</p>
            <p className="mt-1 text-xs text-muted">Map local rooms/categories/properties to external OTA or channel-manager IDs when you connect a provider.</p>
            <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
              <Field label="Property"><Select value={mapForm.property_id} onChange={(e) => setMapForm({ ...mapForm, property_id: e.target.value })}><option value="">Select property</option>{propertyOptions.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}</Select></Field>
              <Field label="Provider"><Select value={mapForm.provider} onChange={(e) => setMapForm({ ...mapForm, provider: e.target.value })}><option value="agoda">Agoda</option><option value="booking_com">Booking.com</option><option value="expedia">Expedia</option><option value="airbnb">Airbnb</option><option value="channex">Channex</option><option value="ical">iCal</option><option value="direct_website">Direct website</option></Select></Field>
              <Field label="Local entity type"><Select value={mapForm.local_entity_type} onChange={(e) => setMapForm({ ...mapForm, local_entity_type: e.target.value, local_entity_id: "" })}><option value="accommodation_unit">Accommodation unit</option><option value="accommodation_category">Accommodation category</option><option value="property">Property</option></Select></Field>
              <Field label="Local entity">
                <Select value={mapForm.local_entity_id} onChange={(e) => setMapForm({ ...mapForm, local_entity_id: e.target.value })}>
                  <option value="">Select local entity</option>
                  {mapForm.local_entity_type === "property" && (properties.data ?? []).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                  {mapForm.local_entity_type === "accommodation_unit" && (units.data ?? []).filter((u) => !mapForm.property_id || u.property_id === mapForm.property_id).map((u) => <option key={u.id} value={u.id}>{u.name || u.code}</option>)}
                  {mapForm.local_entity_type === "accommodation_category" && (categories.data ?? []).filter((c) => !mapForm.property_id || c.property_id === mapForm.property_id).map((c) => <option key={c.id} value={c.id}>{c.name || c.code}</option>)}
                </Select>
              </Field>
              <Field label="External entity type"><Input value={mapForm.external_entity_type} onChange={(e) => setMapForm({ ...mapForm, external_entity_type: e.target.value })} placeholder="room_type / property / rate_plan" /></Field>
              <Field label="External entity ID"><Input value={mapForm.external_entity_id} onChange={(e) => setMapForm({ ...mapForm, external_entity_id: e.target.value })} placeholder="Provider ID" /></Field>
            </div>
            <div className="mt-4 flex justify-end">
              <Button onClick={() => createMap.mutate()} disabled={createMap.isPending || !mapForm.property_id || !mapForm.local_entity_id || !mapForm.external_entity_id}>
                {createMap.isPending ? "Saving..." : "Save mapping"}
              </Button>
            </div>
          </div>

          {(mappings.data?.length ?? 0) > 0 ? (
            <DataTable
              storageKey="integrations-mappings"
              rows={mappings.data ?? []}
              rowKey={(r) => r.id}
              columns={[
                { key: "provider", header: "Provider", render: (r) => <span className="font-medium text-ink capitalize">{String(r.provider).replaceAll("_", " ")}</span> },
                { key: "local", header: "Local", render: (r) => {
                  const localId = String(r.local_entity_id);
                  const name =
                    r.local_entity_type === "property" ? (properties.data ?? []).find((p) => p.id === localId)?.name :
                    r.local_entity_type === "accommodation_unit" ? (units.data ?? []).find((u) => u.id === localId)?.name || (units.data ?? []).find((u) => u.id === localId)?.code :
                    r.local_entity_type === "accommodation_category" ? (categories.data ?? []).find((c) => c.id === localId)?.name :
                    undefined;
                  return <span className="text-sm text-muted">{String(r.local_entity_type).replaceAll("_", " ")} · <span className="font-medium text-ink">{name || `ID ${localId.slice(0, 8)}`}</span></span>;
                } },
                { key: "external", header: "External", render: (r) => <span className="text-sm text-muted">{r.external_entity_type} · <span className="font-medium text-ink">{r.external_entity_id}</span></span> },
                { key: "dir", header: "Direction", render: (r) => <span className="text-sm text-muted">{r.direction}</span> },
              ]}
            />
          ) : (
            <p className="text-sm text-muted">No mappings yet. Add mappings when connecting OTA or channel-manager APIs.</p>
          )}
        </div>
      </Section>

      <Section title="Channel sync jobs" actions={<Button variant="secondary" onClick={() => processJobs.mutate()} disabled={processJobs.isPending}><RefreshCw size={14} /> Process pending</Button>}>
        {syncJobs.isLoading ? (
          <div className="space-y-2">{[1, 2].map((i) => <Skeleton key={i} className="h-10 w-full" />)}</div>
        ) : syncJobs.error ? (
          <ErrorState message={syncJobs.error.message} onRetry={() => void syncJobs.refetch()} />
        ) : (syncJobs.data?.length ?? 0) === 0 ? (
          <EmptyState title="No sync jobs yet" description="When channel adapters are connected, reservation and availability changes will be queued here for reliable delivery." />
        ) : (
          <DataTable
            storageKey="integrations-sync-jobs"
            rows={(syncJobs.data ?? []).slice(0, 20)}
            rowKey={(r) => r.id}
            columns={[
              { key: "provider", header: "Provider", render: (r) => <span className="text-sm font-medium text-ink capitalize">{r.provider.replaceAll("_", " ")}</span> },
              { key: "resource", header: "Resource", render: (r) => <span className="text-sm text-muted">{r.resource_type}{r.resource_id ? ` · ${r.resource_id.slice(0, 8)}` : ""}</span> },
              { key: "dir", header: "Direction", render: (r) => <span className="text-sm text-muted">{r.direction}</span> },
              { key: "status", header: "Status", render: (r) => <StatusBadge status={r.status} /> },
              { key: "attempts", header: "Attempts", render: (r) => <span className="text-sm text-muted">{r.attempts}</span> },
              { key: "err", header: "Last error", render: (r) => <span className="text-xs text-muted">{r.last_error || "—"}</span> },
            ]}
          />
        )}
      </Section>

      <Section title="How it works" actions={null}>
        <div className="grid gap-3 md:grid-cols-3 text-sm">
          <StepCard icon={<Globe size={16} />} title="1. Connect a website" text="Create a connection for the property, choose the booking mode, and copy the API key." />
          <StepCard icon={<Link2 size={16} />} title="2. Website sends requests" text="Your website calls the public booking API to check availability and submit requests securely." />
          <StepCard icon={<PlugZap size={16} />} title="3. Staff review & confirm" text="Requests appear in Reservations → Website Requests for review, deposit handling, and confirmation." />
        </div>
      </Section>

      <Modal open={createOpen} title="Add website booking connection" onClose={() => setCreateOpen(false)}>
        <div className="grid gap-5">
          <div className="grid gap-4">
            <Field label="Property">
              <Select id="wc-property" value={form.property_id} onChange={(e) => setForm({ ...form, property_id: e.target.value })}>
                <option value="">Select a property</option>
                {propertyOptions.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </Select>
            </Field>
            <Field label="Connection name">
              <Input id="wc-name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Villa 123 Website" />
            </Field>
            <Field label="Website domain (optional)">
              <Input id="wc-domain" value={form.website_domain} onChange={(e) => setForm({ ...form, website_domain: e.target.value })} placeholder="https://villa123.lk" />
            </Field>
            <Field label="Allowed origins (comma separated)" hint="Leave empty to allow any origin. For production, set your real website domains.">
              <Input id="wc-origins" value={form.allowed_origins} onChange={(e) => setForm({ ...form, allowed_origins: e.target.value })} placeholder="https://villa123.lk, https://www.villa123.lk" />
            </Field>
            <Field label="Booking mode">
              <Select id="wc-mode" value={form.booking_mode} onChange={(e) => setForm({ ...form, booking_mode: e.target.value as typeof form.booking_mode })}>
                <option value="request_to_book">Request to book (staff approves)</option>
                <option value="instant_confirmation">Instant confirmation (auto-confirm when available)</option>
                <option value="deposit_confirmation">Deposit-based confirmation</option>
              </Select>
            </Field>
          </div>

          <div className="border-t border-line pt-4">
            <p className="text-sm font-medium text-ink">Pricing & policy</p>
            <p className="mt-1 text-xs text-muted">These defaults are used for public quotes and deposit/hold handling.</p>
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <Field label="Currency"><Input id="wc-currency" value={form.currency_code} onChange={(e) => setForm({ ...form, currency_code: e.target.value.toUpperCase() })} /></Field>
              <Field label="Base nightly rate (fallback)" hint="Used when no rate plan is configured."><Input id="wc-rate" value={form.base_nightly_rate} onChange={(e) => setForm({ ...form, base_nightly_rate: e.target.value })} placeholder="25000" /></Field>
              <Field label="Deposit type"><Select id="wc-deptype" value={form.deposit_type} onChange={(e) => setForm({ ...form, deposit_type: e.target.value })}><option value="percent">Percent</option><option value="fixed">Fixed amount</option></Select></Field>
              <Field label="Deposit value"><Input id="wc-depval" value={form.deposit_value} onChange={(e) => setForm({ ...form, deposit_value: e.target.value })} /></Field>
              <Field label="Hold hours"><Input id="wc-hold" type="number" min={1} value={form.hold_hours} onChange={(e) => setForm({ ...form, hold_hours: e.target.value })} /></Field>
              <Field label="Hold inventory on request">
                <Select id="wc-holdinv" value={form.hold_inventory_on_request} onChange={(e) => setForm({ ...form, hold_inventory_on_request: e.target.value })}>
                  <option value="false">No (review first)</option>
                  <option value="true">Yes (temporary hold)</option>
                </Select>
              </Field>
            </div>
          </div>

          <div className="flex justify-end gap-2 border-t border-line pt-4">
            <Button variant="secondary" onClick={() => setCreateOpen(false)}>Cancel</Button>
            <Button onClick={() => create.mutate()} disabled={create.isPending || !form.property_id || !form.name.trim()}>
              {create.isPending ? "Creating..." : "Create connection"}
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
      return "Request to book";
    case "instant_confirmation":
      return "Instant confirmation";
    case "deposit_confirmation":
      return "Deposit confirmation";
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
