import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  createPlatformTenant,
  createTenantAdmin,
  getPlatformStats,
  grantPlatformAdmin,
  listPlatformAdmins,
  listPlatformTenants,
  listPlatformUsers,
  setPlatformAdminStatus,
  updatePlatformTenant,
} from "../api";
import { Button } from "../components/ui/button";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { StatusBadge } from "../components/ui/badge";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { errorMessage } from "../lib/error-copy";
import { t } from "../i18n/messages";
import { scrollToSection } from "../lib/scroll-to-section";
import { toast } from "../components/ui/toast";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";

type TenantRow = Awaited<ReturnType<typeof listPlatformTenants>>[number];

interface Props {
  token: string;
}

const emptyTenant = { code: "", name: "", region_code: "eu-west", currency_code: "LKR", timezone: "UTC" };

export function PlatformAdmin({ token }: Props) {
  const queryClient = useQueryClient();
  const [tenantForm, setTenantForm] = useState(emptyTenant);
  const [selectedTenant, setSelectedTenant] = useState<string | null>(null);
  const [tenantName, setTenantName] = useState("");
  const [tenantStatus, setTenantStatus] = useState("active");
  const [adminUserId, setAdminUserId] = useState("");
  const [tenantAdminForm, setTenantAdminForm] = useState({ email: "", display_name: "", password: "" });

  useUnsavedChanges(
    !!(tenantForm.code || tenantForm.name || tenantForm.region_code !== "eu-west" || tenantForm.currency_code !== "LKR" || tenantForm.timezone !== "UTC") ||
    !!(tenantName || tenantStatus !== "active") ||
    !!adminUserId ||
    !!(tenantAdminForm.email || tenantAdminForm.display_name || tenantAdminForm.password),
  );

  const tenants = useQuery({ queryKey: ["platform-tenants"], queryFn: () => listPlatformTenants(token) });
  const stats = useQuery({ queryKey: ["platform-stats"], queryFn: () => getPlatformStats(token) });
  const admins = useQuery({ queryKey: ["platform-admins"], queryFn: () => listPlatformAdmins(token) });
  const users = useQuery({ queryKey: ["platform-users"], queryFn: () => listPlatformUsers(token) });
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["platform-tenants"] });
    void queryClient.invalidateQueries({ queryKey: ["platform-admins"] });
  };

  const createTenant = useMutation({
    mutationFn: () => createPlatformTenant(token, tenantForm),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["platform-tenants"] });
      const previous = queryClient.getQueryData<TenantRow[]>(["platform-tenants"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<TenantRow[]>(["platform-tenants"], (rows = []) => [
        {
          id: tempId,
          code: tenantForm.code || "...",
          name: tenantForm.name || "New tenant",
          status: "trial",
          region_code: tenantForm.region_code,
        } as TenantRow,
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (_error: Error, _variables: void, context: { previous?: TenantRow[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["platform-tenants"], context.previous);
      }
      toast(_error.message, "error");
    },
    onSuccess: (row, _variables, context) => {
      queryClient.setQueryData<TenantRow[]>(["platform-tenants"], (rows = []) =>
        rows.map((item) => (item.id === context?.tempId ? ({ ...item, ...row } as TenantRow) : item)),
      );
      setTenantForm(emptyTenant);
      toast(t("platform.tenantCreated"), "success");
    },
    onSettled: invalidate,
  });
  const updateTenant = useMutation({
    mutationFn: () =>
      updatePlatformTenant(token, selectedTenant!, {
        name: tenantName || undefined,
        status: tenantStatus || undefined,
      }),
    onSuccess: () => {
      invalidate();
      toast(t("platform.tenantUpdated"), "success");
    },
  });
  const grantAdmin = useMutation({
    mutationFn: () => grantPlatformAdmin(token, adminUserId),
    onSuccess: () => {
      setAdminUserId("");
      invalidate();
      toast(t("platform.adminGranted"), "success");
    },
  });
  const setAdminStatus = useMutation({
    mutationFn: ({ userId, status }: { userId: string; status: string }) =>
      setPlatformAdminStatus(token, userId, status),
    onSuccess: (_data, variables) => {
      invalidate();
      if (variables.status === "suspended") {
        toast(t("platform.adminUpdated"), "info", {
          label: t("ui.undo"),
          onClick: () => setAdminStatus.mutate({ userId: variables.userId, status: "active" }),
        });
      } else {
        toast(t("platform.adminUpdated"), "success");
      }
    },
  });
  const createTenantAdminMutation = useMutation({
    mutationFn: () => createTenantAdmin(token, selectedTenant!, tenantAdminForm),
    onSuccess: (data) => {
      setTenantAdminForm({ email: "", display_name: "", password: "" });
      toast(t("platform.tenantAdminCreated", { email: data.email }), "success");
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  const error = createTenant.error ?? updateTenant.error ?? grantAdmin.error ?? setAdminStatus.error;
  const forbidden = tenants.error ?? admins.error;

  return (
    <div className="grid gap-6">
      <PageHeader title={t("platform.title")} subtitle={t("platform.subtitle")} />

      {stats.data && (
        <div role="group" aria-label={t("platform.stats")} className="flex flex-wrap gap-2 text-sm">
          {(
            [
              [t("platform.statUsers"), stats.data.users?.total ?? 0],
              [t("platform.statActiveUsers"), stats.data.users?.active ?? 0],
              [t("platform.statAdmins"), stats.data.platform_admins?.active ?? 0],
              [
                t("platform.statTenants"),
                Object.values(stats.data.tenants ?? {}).reduce((sum, count) => sum + (count ?? 0), 0),
              ],
            ] as [string, number][]
          ).map(([label, value]) => (
            <span key={label} className="rounded-full border border-line bg-surface px-3 py-1 shadow-card">
              <span className="text-muted">{label}</span> <strong className="tabular-nums text-ink">{value}</strong>
            </span>
          ))}
        </div>
      )}
      <InlineError error={stats.error} onRetry={() => void stats.refetch()} />
      {(error || forbidden) && <InlineError error={error ?? forbidden} />}

      <Section title={t("platform.tenants")}>
        {tenants.error ? (
          <ErrorState message={errorMessage(tenants.error)} onRetry={() => void tenants.refetch()} />
        ) : (
          <DataTable
            storageKey="platform-tenants"
            caption={t("platform.captionTenants")}
            columns={[
              {
                key: "code",
                header: t("common.code"),
                sortable: true,
                render: (row) => <span className="font-mono">{row.code}</span>,
              },
              { key: "name", header: t("common.name"), sortable: true },
              { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
              { key: "region_code", header: t("platform.region"), sortable: true },
              {
                key: "select",
                header: t("common.select"),
                render: (row) => (
                  <Button
                    variant="ghost"
                    onClick={() => {
                      setSelectedTenant(row.id);
                      setTenantName(row.name);
                      setTenantStatus(row.status);
                    }}
                  >
                    {selectedTenant === row.id ? t("common.selected") : t("common.select")}
                  </Button>
                ),
              },
            ]}
            rows={tenants.data ?? []}
            rowKey={(row) => row.id}
            loading={tenants.isLoading}
            searchable
            emptyTitle={t("platform.emptyTenants")}
            emptyDescription={t("platform.emptyTenantsDesc")}
            emptyAction={
              <Button variant="secondary" onClick={() => scrollToSection("new-tenant")}>
                {t("platform.createTenant")}
              </Button>
            }
          />
        )}
      </Section>

      <Section title={t("platform.newTenant")}>
        <div id="new-tenant" className="grid max-w-2xl gap-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label={t("common.code")}>
              <Input
                placeholder={t("common.code")}
                value={tenantForm.code}
                onChange={(e) => setTenantForm({ ...tenantForm, code: e.target.value })}
              />
            </Field>
            <Field label={t("common.name")}>
              <Input
                placeholder={t("common.name")}
                value={tenantForm.name}
                onChange={(e) => setTenantForm({ ...tenantForm, name: e.target.value })}
              />
            </Field>
            <Field label={t("platform.region")}>
              <Input
                placeholder={t("platform.region")}
                value={tenantForm.region_code}
                onChange={(e) => setTenantForm({ ...tenantForm, region_code: e.target.value })}
              />
            </Field>
            <Field label={t("platform.timezone")}>
              <Input
                placeholder={t("platform.timezone")}
                value={tenantForm.timezone}
                onChange={(e) => setTenantForm({ ...tenantForm, timezone: e.target.value })}
              />
            </Field>
            <div className="sm:max-w-32">
              <Field label={t("platform.currency")}>
                <Input
                  maxLength={3}
                  className="uppercase"
                  placeholder={t("platform.currency")}
                  value={tenantForm.currency_code}
                  onChange={(e) => setTenantForm({ ...tenantForm, currency_code: e.target.value })}
                />
              </Field>
            </div>
          </div>
          <InlineError error={createTenant.error} />
          <Button className="w-40" disabled={createTenant.isPending} onClick={() => createTenant.mutate()}>
            {t("platform.createTenant")}
          </Button>
        </div>
      </Section>

      {selectedTenant && (
        <Section title={t("platform.selectedTenant")}>
          <div className="grid max-w-xl gap-3">
            <Field label={t("common.name")}>
              <Input placeholder={t("common.name")} value={tenantName} onChange={(e) => setTenantName(e.target.value)} />
            </Field>
            <Field label={t("platform.tenantStatus")}>
              <Select
                aria-label={t("platform.tenantStatus")}
                value={tenantStatus}
                onChange={(e) => setTenantStatus(e.target.value)}
              >
                <option value="trial">Trial</option>
                <option value="active">Active</option>
                <option value="suspended">Suspended</option>
                <option value="cancelled">Cancelled</option>
              </Select>
            </Field>
            <InlineError error={updateTenant.error} />
            <Button
              className="w-40"
              variant="secondary"
              onClick={() => updateTenant.mutate()}
              disabled={updateTenant.isPending}
            >
              {t("platform.updateTenant")}
            </Button>

            <div className="mt-2 grid gap-3 border-t border-line pt-3">
              <p className="text-sm font-medium">{t("platform.tenantAdminTitle")}</p>
              <div className="grid gap-3 sm:grid-cols-2">
                <Field label={t("common.email")}>
                  <Input
                    placeholder={t("common.email")}
                    value={tenantAdminForm.email}
                    onChange={(e) => setTenantAdminForm({ ...tenantAdminForm, email: e.target.value })}
                  />
                </Field>
                <Field label="Display name">
                  <Input
                    placeholder={t("common.name")}
                    value={tenantAdminForm.display_name}
                    onChange={(e) => setTenantAdminForm({ ...tenantAdminForm, display_name: e.target.value })}
                  />
                </Field>
                <Field label={t("login.password")}>
                  <Input
                    type="password"
                    autoComplete="new-password"
                    placeholder={t("login.password")}
                    value={tenantAdminForm.password}
                    onChange={(e) => setTenantAdminForm({ ...tenantAdminForm, password: e.target.value })}
                  />
                </Field>
              </div>
              <InlineError error={createTenantAdminMutation.error} />
              <Button
                className="w-56"
                variant="secondary"
                disabled={
                  !tenantAdminForm.email || tenantAdminForm.password.length < 8 || createTenantAdminMutation.isPending
                }
                onClick={() => createTenantAdminMutation.mutate()}
              >
                {t("platform.createTenantAdmin")}
              </Button>
            </div>
          </div>
        </Section>
      )}

      <Section title={t("platform.admins")}>
        <InlineError error={users.error} onRetry={() => void users.refetch()} />
        <InlineError error={setAdminStatus.error} />
        {admins.error ? (
          <ErrorState message={errorMessage(admins.error)} onRetry={() => void admins.refetch()} />
        ) : (
          <DataTable
            storageKey="platform-admins"
            caption={t("platform.captionAdmins")}
            columns={[
              {
                key: "user_id",
                header: t("platform.user"),
                render: (row) => {
                  const user = (users.data ?? []).find((candidate) => candidate.id === row.user_id);
                  if (!user) {
                    return <span className="text-muted">{users.error ? "—" : t("platform.unknownUser")}</span>;
                  }
                  return <span>{user.display_name ? `${user.display_name} (${user.email})` : user.email}</span>;
                },
              },
              { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
              {
                key: "actions",
                header: t("common.actions"),
                render: (row) => (
                  <Button
                    variant="ghost"
                    disabled={setAdminStatus.isPending}
                    onClick={() =>
                      setAdminStatus.mutate({
                        userId: row.user_id,
                        status: row.status === "active" ? "suspended" : "active",
                      })
                    }
                  >
                    {row.status === "active" ? t("platform.suspend") : t("platform.activate")}
                  </Button>
                ),
              },
            ]}
            rows={admins.data ?? []}
            rowKey={(row) => row.id}
            loading={admins.isLoading || users.isLoading}
            searchable
            emptyTitle={t("platform.emptyAdmins")}
            emptyDescription={t("platform.emptyAdminsDesc")}
            emptyAction={
              <Button variant="secondary" onClick={() => scrollToSection("grant-admin")}>
                {t("platform.grant")}
              </Button>
            }
          />
        )}
      </Section>

      <Section title={t("platform.grant")}>
        <div id="grant-admin" className="grid max-w-xl gap-3">
          <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-end">
            <Field label={t("platform.userToGrant")}>
              <Select
                aria-label={t("platform.userToGrant")}
                value={adminUserId}
                onChange={(e) => setAdminUserId(e.target.value)}
                disabled={users.isLoading || !!users.error}
              >
                <option value="">{users.isLoading ? t("common.loading") : t("platform.selectUser")}</option>
                {(users.data ?? [])
                  .filter((u) => !(admins.data ?? []).some((a) => a.user_id === u.id))
                  .map((u) => (
                    <option key={u.id} value={u.id}>
                      {u.display_name || u.email} ({u.email})
                    </option>
                  ))}
              </Select>
            </Field>
            <Button
              variant="secondary"
              onClick={() => grantAdmin.mutate()}
              disabled={grantAdmin.isPending || !adminUserId || !!users.error}
            >
              {t("platform.grant")}
            </Button>
          </div>
          <InlineError error={grantAdmin.error} />
        </div>
      </Section>
    </div>
  );
}
