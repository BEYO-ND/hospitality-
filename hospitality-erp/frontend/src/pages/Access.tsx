import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import {
  createRole,
  createTenantUser,
  getTenantUserStats,
  getPermissions,
  getRole,
  getTenantUser,
  listDepartments,
  inviteMember,
  listInvitations,
  listAllPermissions,
  listAuditLog,
  listTenantSettings,
  listMemberships,
  listRoles,
  resetTenantUserPassword,
  revokeInvitation,
  setMembershipRoles,
  setMembershipStatus,
  setRolePermissions,
  setTenantSetting,
  updateRole,
  updateTenantUser,
} from "../api";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { Checkbox } from "../components/ui/checkbox";
import { ConfirmDialog } from "../components/ui/confirm-dialog";
import { CopyText } from "../components/ui/copy-text";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { SettingEditor } from "../components/ui/setting-editor";
import { Badge, StatusBadge } from "../components/ui/badge";
import { DataTable } from "../components/ui/data-table";
import { Drawer } from "../components/ui/drawer";
import { toast } from "../components/ui/toast";
import { PageHeader, Section } from "../components/layout/page";
import { t } from "../i18n/messages";
import { formatDateTime, humanizeCode } from "../lib/format";
import { scrollToSection } from "../lib/scroll-to-section";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";

type RoleRow = Awaited<ReturnType<typeof listRoles>>[number];

interface Props {
  token: string;
}

export function Access({ token }: Props) {
  const queryClient = useQueryClient();
  const [roleForm, setRoleForm] = useState({ code: "", name: "" });
  const [selectedMembership, setSelectedMembership] = useState<string | null>(null);
  const [selectedRoles, setSelectedRoles] = useState<string[]>([]);
  const [invite, setInvite] = useState({ email: "", initial_role_id: "" });
  const [inviteToken, setInviteToken] = useState<string | null>(null);
  const [userForm, setUserForm] = useState({ email: "", display_name: "", password: "" });
  const [userRoles, setUserRoles] = useState<string[]>([]);
  const [resetPassword, setResetPassword] = useState("");
  const [detailMembership, setDetailMembership] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [userDepartment, setUserDepartment] = useState("");
  const [userJobTitle, setUserJobTitle] = useState("");
  const [selectedRole, setSelectedRole] = useState<string | null>(null);
  const [rolePermissionIds, setRolePermissionIds] = useState<string[]>([]);
  const [permissionSearch, setPermissionSearch] = useState("");
  const [settingForm, setSettingForm] = useState<{
    key: string;
    value: Record<string, unknown>;
    valid: boolean;
  }>({ key: "", value: {}, valid: true });

  useUnsavedChanges(
    !!(roleForm.code || roleForm.name) ||
    !!(invite.email || invite.initial_role_id) ||
    !!inviteToken ||
    !!(userForm.email || userForm.display_name || userForm.password) ||
    userRoles.length > 0 ||
    !!resetPassword ||
    !!(editName || userDepartment || userJobTitle) ||
    !!selectedRole ||
    !!settingForm.key,
  );

  const roles = useQuery({ queryKey: ["roles"], queryFn: () => listRoles(token) });
  const tenantSettings = useQuery({ queryKey: ["tenant-settings"], queryFn: () => listTenantSettings(token) });
  const memberships = useQuery({ queryKey: ["memberships"], queryFn: () => listMemberships(token) });
  const permissions = useQuery({ queryKey: ["permissions"], queryFn: () => getPermissions(token) });
  const departments = useQuery({
    queryKey: ["departments"],
    queryFn: () => listDepartments(token),
    enabled: (permissions.data ?? []).includes("property.department.read"),
  });
  const canReadAudit = (permissions.data ?? []).includes("audit.read");
  const [auditActionFilter, setAuditActionFilter] = useState("");
  const [auditResultFilter, setAuditResultFilter] = useState("");
  const canInvite = (permissions.data ?? []).includes("identity.membership.invite");
  const invitations = useQuery({
    queryKey: ["invitations"],
    queryFn: () => listInvitations(token),
    enabled: canInvite,
  });
  const roleDetail = useQuery({
    queryKey: ["role", selectedRole],
    queryFn: () => getRole(token, selectedRole!),
    enabled: selectedRole !== null,
  });
  useEffect(() => {
    if (roleDetail.data) {
      setRolePermissionIds(roleDetail.data.permission_ids);
    }
  }, [roleDetail.data]);
  const allPermissions = useQuery({
    queryKey: ["all-permissions"],
    queryFn: () => listAllPermissions(token),
    enabled: selectedRole !== null,
  });
  const userDetail = useQuery({
    queryKey: ["tenant-user", detailMembership],
    queryFn: () => getTenantUser(token, detailMembership!),
    enabled: detailMembership !== null,
  });
  useEffect(() => {
    if (userDetail.data) {
      setEditName(userDetail.data.display_name ?? "");
    }
  }, [userDetail.data]);
  const auditLog = useQuery({
    queryKey: ["audit-log"],
    queryFn: () => listAuditLog(token),
    enabled: canReadAudit,
  });
  const stats = useQuery({ queryKey: ["user-stats"], queryFn: () => getTenantUserStats(token) });
  const actorLabel = (actorId: string | null) => {
    if (!actorId) {
      return t("access.systemActor");
    }
    const membership = (memberships.data ?? []).find((row) => row.user_id === actorId);
    return membership?.display_name || membership?.email || (memberships.isLoading ? t("common.loading") : t("access.unknownActor"));
  };
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["roles"] });
    void queryClient.invalidateQueries({ queryKey: ["invitations"] });
    void queryClient.invalidateQueries({ queryKey: ["memberships"] });
  };

  const createRoleMutation = useMutation({
    mutationFn: () => createRole(token, roleForm),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: ["roles"] });
      const previous = queryClient.getQueryData<RoleRow[]>(["roles"]);
      const tempId = `pending-${Date.now()}`;
      queryClient.setQueryData<RoleRow[]>(["roles"], (rows = []) => [
        { id: tempId, code: roleForm.code || "...", name: roleForm.name || "New role", status: "active" } as RoleRow,
        ...rows,
      ]);
      return { previous, tempId };
    },
    onError: (_error: Error, _variables: void, context: { previous?: RoleRow[] } | undefined) => {
      if (context?.previous) {
        queryClient.setQueryData(["roles"], context.previous);
      }
    },
    onSuccess: (row, _variables, context) => {
      queryClient.setQueryData<RoleRow[]>(["roles"], (rows = []) =>
        rows.map((item) => (item.id === context?.tempId ? ({ ...item, ...row } as RoleRow) : item)),
      );
      setRoleForm({ code: "", name: "" });
    },
    onSettled: invalidate,
  });
  const assignMutation = useMutation({
    mutationFn: () => setMembershipRoles(token, selectedMembership!, selectedRoles),
    onSuccess: invalidate,
  });
  const inviteMutation = useMutation({
    mutationFn: () =>
      inviteMember(token, {
        email: invite.email,
        initial_role_id: invite.initial_role_id || undefined,
      }),
    onSuccess: (data) => {
      setInviteToken(data.token);
      setInvite({ email: "", initial_role_id: "" });
      invalidate();
    },
  });
  const revokeInvitationMutation = useMutation({
    mutationFn: (invitationId: string) => revokeInvitation(token, invitationId),
    onSuccess: () => {
      toast(t("access.invitationRevoked"), "success");
      void queryClient.invalidateQueries({ queryKey: ["invitations"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });
  const membershipStatus = useMutation({
    mutationFn: ({ id, status }: { id: string; status: "active" | "suspended" | "removed" }) =>
      setMembershipStatus(token, id, status),
    onSuccess: (_data, variables) => {
      invalidate();
      if (variables.status === "active") {
        toast(t("access.membershipActivated"), "success");
        return;
      }
      toast(variables.status === "removed" ? t("access.membershipRemoved") : t("access.membershipSuspended"), "info", {
        label: t("ui.undo"),
        onClick: () => membershipStatus.mutate({ id: variables.id, status: "active" }),
      });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });
  const roleStatus = useMutation({
    mutationFn: ({ id, status }: { id: string; status: "active" | "inactive" }) => updateRole(token, id, { status }),
    onSuccess: () => {
      toast(t("access.roleUpdated"), "success");
      void queryClient.invalidateQueries({ queryKey: ["roles"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });
  const [memberToRemove, setMemberToRemove] = useState<{ id: string; email: string } | null>(null);
  const [memberToSuspend, setMemberToSuspend] = useState<{ id: string; email: string } | null>(null);
  const saveSetting = useMutation({
    mutationFn: () => setTenantSetting(token, settingForm.key, settingForm.value),
    onSuccess: () => {
      toast(t("access.settingSaved"), "success");
      setSettingForm({ key: "", value: {}, valid: true });
      void queryClient.invalidateQueries({ queryKey: ["tenant-settings"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });
  const saveRolePermissions = useMutation({
    mutationFn: () => setRolePermissions(token, selectedRole!, rolePermissionIds),
    onSuccess: () => {
      toast(t("access.permissionsSaved"), "success");
      void queryClient.invalidateQueries({ queryKey: ["role", selectedRole] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });
  const saveUser = useMutation({
    mutationFn: () => updateTenantUser(token, detailMembership!, { display_name: editName }),
    onSuccess: () => {
      toast(t("access.userUpdated"), "success");
      void queryClient.invalidateQueries({ queryKey: ["memberships"] });
      void queryClient.invalidateQueries({ queryKey: ["tenant-user", detailMembership] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });
  const createUser = useMutation({
    mutationFn: () =>
      createTenantUser(token, {
        ...userForm,
        role_ids: userRoles,
        department_id: userDepartment || undefined,
        job_title: userJobTitle || undefined,
      }),
    onSuccess: () => {
      setUserForm({ email: "", display_name: "", password: "" });
      setUserRoles([]);
      setUserDepartment("");
      setUserJobTitle("");
      toast(t("access.userCreated"), "success");
      void queryClient.invalidateQueries({ queryKey: ["memberships"] });
      void queryClient.invalidateQueries({ queryKey: ["user-stats"] });
    },
    onError: (error: Error) => toast(error.message, "error"),
  });
  const resetUserPassword = useMutation({
    mutationFn: (membershipId: string) => resetTenantUserPassword(token, membershipId, resetPassword),
    onSuccess: (data) => {
      setResetPassword("");
      toast(t("access.passwordReset", { count: data.revoked_sessions }), "success");
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  const error =
    createRoleMutation.error ?? assignMutation.error ?? inviteMutation.error ?? saveRolePermissions.error;

  function toggleRole(roleId: string) {
    setSelectedRoles((current) =>
      current.includes(roleId) ? current.filter((id) => id !== roleId) : [...current, roleId],
    );
  }

  return (
    <div className="grid gap-6">
      <PageHeader title={t("access.title")} subtitle={t("access.subtitle")} />
      {stats.data && (
        <div className="flex flex-wrap gap-2 text-sm">
          {(
            [
              [t("access.statTotal"), stats.data.total],
              [t("access.statActive"), stats.data.active],
              [t("access.statSuspended"), stats.data.suspended],
              [t("access.statWithRoles"), stats.data.with_roles],
            ] as [string, number][]
          ).map(([label, value]) => (
            <span key={label} className="rounded-full border border-line bg-surface px-3 py-1">
              <span className="text-muted">{label}</span> <strong className="tabular-nums">{value}</strong>
            </span>
          ))}
        </div>
      )}
      {stats.error && <InlineError error={stats.error} onRetry={() => void stats.refetch()} />}
      {permissions.error && <InlineError error={permissions.error} onRetry={() => void permissions.refetch()} />}
      {error && <InlineError error={error} />}

      <Section title={t("access.roles")}>
        {roles.error ? (
          <ErrorState message={roles.error.message} onRetry={() => void roles.refetch()} />
        ) : (
          <DataTable
            storageKey="access-roles"
            caption={t("access.roles")}
            columns={[
              {
                key: "code",
                header: t("common.code"),
                sortable: true,
                render: (row) => <span className="font-mono">{row.code}</span>,
              },
              { key: "name", header: t("common.name"), sortable: true },
              { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
              {
                key: "role_action",
                header: t("common.action"),
                render: (row) => (
                  <span className="flex flex-wrap items-center gap-2">
                    <Button
                      variant="ghost"
                      onClick={() => {
                        setSelectedRole(row.id);
                        setPermissionSearch("");
                      }}
                    >
                      {t("access.permissions")}
                    </Button>
                    <Button
                      variant="ghost"
                      disabled={roleStatus.isPending}
                      onClick={() =>
                        roleStatus.mutate({ id: row.id, status: row.status === "active" ? "inactive" : "active" })
                      }
                    >
                      {row.status === "active" ? t("access.deactivateRole") : t("access.activateRole")}
                    </Button>
                  </span>
                ),
              },
            ]}
            rows={roles.data ?? []}
            rowKey={(row) => row.id}
            loading={roles.isLoading}
            searchable
            emptyTitle={t("access.emptyRoles")}
            emptyDescription={t("access.emptyRolesDesc")}
            emptyAction={
              !roles.error ? (
                <Button variant="secondary" onClick={() => scrollToSection("new-role")}>
                  {t("access.createRole")}
                </Button>
              ) : undefined
            }
          />
        )}
      </Section>

      {selectedRole && (
        <Section
          title={t("access.rolePermissions", {
            code: roleDetail.data?.code ?? (roleDetail.isLoading ? t("common.loading") : "—"),
          })}
        >
          <div className="grid max-w-xl gap-2">
            {roleDetail.error && (
              <InlineError error={roleDetail.error} onRetry={() => void roleDetail.refetch()} />
            )}
            {allPermissions.error && (
              <InlineError error={allPermissions.error} onRetry={() => void allPermissions.refetch()} />
            )}
            <Field label={t("access.searchPermissions")}>
              <Input
                placeholder={t("access.searchPermissions")}
                value={permissionSearch}
                onChange={(event) => setPermissionSearch(event.target.value)}
              />
            </Field>
            {!allPermissions.error && (
              (() => {
                const q = permissionSearch.trim().toLowerCase();
                const filtered = (allPermissions.data ?? []).filter((row) => !q || row.code.toLowerCase().includes(q));
                const allFilteredIds = filtered.map((r) => r.id);
                const allSelected = allFilteredIds.length > 0 && allFilteredIds.every((id) => rolePermissionIds.includes(id));
                return (
                  <>
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
                      <span>{t("access.permissionsSelected", { count: rolePermissionIds.length })}</span>
                      <div className="flex flex-wrap gap-2">
                        <Button
                          variant="ghost"
                          className="min-h-10 px-3 text-xs"
                          onClick={() => setRolePermissionIds((cur) => Array.from(new Set([...cur, ...allFilteredIds])))}
                        >
                          {t("access.selectAllVisible")}
                        </Button>
                        <Button
                          variant="ghost"
                          className="min-h-10 px-3 text-xs"
                          onClick={() =>
                            setRolePermissionIds((cur) => allSelected ? cur.filter((id) => !allFilteredIds.includes(id)) : cur.filter((id) => !allFilteredIds.includes(id)))
                          }
                        >
                          {t("access.clearVisible")}
                        </Button>
                      </div>
                    </div>
                    <div className="grid max-h-80 gap-1 overflow-y-auto rounded-control border border-line p-2 text-sm">
                      {filtered.map((row) => (
                        <label key={row.id} className="flex items-start gap-2">
                          <Checkbox
                            aria-label={row.code}
                            className="mt-0.5 shrink-0"
                            checked={rolePermissionIds.includes(row.id)}
                            onChange={() =>
                              setRolePermissionIds((current) =>
                                current.includes(row.id) ? current.filter((id) => id !== row.id) : [...current, row.id],
                              )
                            }
                          />
                          <span className="grid min-w-0 gap-0.5">
                            <span className="font-medium text-ink">{humanizeCode(row.code)}</span>
                            <span className="break-all font-mono text-xs text-muted">{row.code}</span>
                          </span>
                        </label>
                      ))}
                      {filtered.length === 0 && <p className="px-1 py-2 text-xs text-muted">{t("permissions.empty")}</p>}
                    </div>
                  </>
                );
              })()
            )}
            <Button
              className="w-40"
              variant="secondary"
              disabled={saveRolePermissions.isPending}
              onClick={() => saveRolePermissions.mutate()}
            >
              {t("access.savePermissions")}
            </Button>
          </div>
        </Section>
      )}

      <Section title={t("access.newRole")}>
        <div id="new-role" className="grid max-w-xl gap-3 sm:grid-cols-2">
          <Field label={t("access.roleCode")}>
            <Input
              placeholder={t("common.code")}
              value={roleForm.code}
              onChange={(e) => setRoleForm({ ...roleForm, code: e.target.value })}
            />
          </Field>
          <Field label={t("access.roleName")}>
            <Input
              placeholder={t("common.name")}
              value={roleForm.name}
              onChange={(e) => setRoleForm({ ...roleForm, name: e.target.value })}
            />
          </Field>
          <div className="flex items-end">
            <Button className="w-32" disabled={createRoleMutation.isPending} onClick={() => createRoleMutation.mutate()}>
              {t("access.createRole")}
            </Button>
          </div>
        </div>
      </Section>

      <Section title={t("access.memberships")}>
        {memberships.error ? (
          <ErrorState message={memberships.error.message} onRetry={() => void memberships.refetch()} />
        ) : (
          <DataTable
            storageKey="access-memberships"
            caption="Memberships"
            columns={[
              {
                key: "user_id",
                header: t("access.user"),
                render: (row) => (
                  <span className="grid">
                    <span className="text-sm">{row.email ?? row.display_name ?? "—"}</span>
                    {row.display_name && <span className="text-xs text-muted">{row.display_name}</span>}
                  </span>
                ),
              },
              { key: "status", header: t("common.status"), render: (row) => <StatusBadge status={row.status} /> },
              {
                key: "select",
                header: t("common.select"),
                render: (row) => (
                  <Button
                    variant="ghost"
                    onClick={() => {
                      setSelectedMembership(row.id);
                      setSelectedRoles([]);
                    }}
                  >
                    {selectedMembership === row.id ? t("common.selected") : t("common.select")}
                  </Button>
                ),
              },
              {
                key: "role_codes",
                header: t("access.roles"),
                render: (row) => (
                  <span className="flex flex-wrap gap-1">
                    {row.role_codes.length === 0 ? (
                      <span className="text-muted">—</span>
                    ) : (
                      row.role_codes.map((code) => (
                        <Badge key={code} variant="muted">
                          {code}
                        </Badge>
                      ))
                    )}
                  </span>
                ),
              },
              {
                key: "status_action",
                header: t("common.action"),
                render: (row) => (
                  <span className="flex flex-wrap items-center gap-2">
                    <Button variant="ghost" onClick={() => setDetailMembership(row.id)}>
                      {t("common.details")}
                    </Button>
                    <Button
                      variant="ghost"
                      disabled={membershipStatus.isPending}
                      onClick={() =>
                        row.status === "active"
                          ? setMemberToSuspend({ id: row.id, email: row.email ?? row.display_name ?? "—" })
                          : membershipStatus.mutate({ id: row.id, status: "active" })
                      }
                    >
                      {row.status === "active" ? t("access.suspend") : t("access.activate")}
                    </Button>
                    <Button
                      variant="ghost"
                      className="text-danger"
                      disabled={membershipStatus.isPending}
                      onClick={() => setMemberToRemove({ id: row.id, email: row.email ?? row.display_name ?? "—" })}
                    >
                      {t("access.remove")}
                    </Button>
                  </span>
                ),
              },
            ]}
            rows={memberships.data ?? []}
            rowKey={(row) => row.id}
            loading={memberships.isLoading}
            searchable
            filters={[
              {
                key: "status",
                label: t("common.status"),
                options: ["active", "invited", "suspended", "removed"].map((value) => ({ value, label: humanizeCode(value) })),
              },
              {
                key: "role_codes",
                label: t("access.roles"),
                options: [...new Set((memberships.data ?? []).flatMap((row) => row.role_codes))].map((code) => ({
                  value: code,
                  label: code,
                })),
              },
            ]}
            emptyTitle={t("access.emptyMemberships")}
            emptyDescription={t("access.emptyMembershipsDesc")}
            emptyAction={
              !memberships.error ? (
                <Button variant="secondary" onClick={() => scrollToSection("invite-member")}>
                  {t("access.sendInvitation")}
                </Button>
              ) : undefined
            }
          />
        )}
      </Section>

      {selectedMembership && (
        <Section title={t("access.assignRoles")}>
          <div className="grid max-w-xl gap-3">
            <div className="grid gap-1 text-sm">
              {(roles.data ?? []).map((row) => (
                <label key={row.id} className="flex items-center gap-2">
                  <Checkbox
                    checked={selectedRoles.includes(row.id)}
                    onChange={() => toggleRole(row.id)}
                  />
                  {row.code} - {row.name}
                </label>
              ))}
            </div>
            <Button
              className="w-36"
              variant="secondary"
              disabled={assignMutation.isPending}
              onClick={() => assignMutation.mutate()}
            >
              {t("access.saveRoles")}
            </Button>
            <div className="grid gap-2 border-t border-line pt-3">
              <p className="text-sm font-medium">{t("access.resetPassword")}</p>
              <div className="grid items-end gap-3 sm:grid-cols-[minmax(0,18rem)_auto]">
                <Field label={t("access.newPassword")}>
                  <Input
                    type="password"
                    autoComplete="new-password"
                    placeholder={t("access.tempPassword")}
                    value={resetPassword}
                    onChange={(e) => setResetPassword(e.target.value)}
                  />
                </Field>
                <Button
                  variant="secondary"
                  disabled={resetPassword.length < 8 || resetUserPassword.isPending}
                  onClick={() => resetUserPassword.mutate(selectedMembership!)}
                >
                  {t("access.reset")}
                </Button>
              </div>
            </div>
          </div>
        </Section>
      )}

      <Section title={t("access.newUser")}>
        <div id="new-user" className="grid max-w-xl gap-3 sm:grid-cols-2">
          <Field label={t("access.userEmail")}>
            <Input
              type="email"
              placeholder={t("common.email")}
              value={userForm.email}
              onChange={(e) => setUserForm({ ...userForm, email: e.target.value })}
            />
          </Field>
          <Field label={t("access.userName")}>
            <Input
              placeholder={t("common.name")}
              value={userForm.display_name}
              onChange={(e) => setUserForm({ ...userForm, display_name: e.target.value })}
            />
          </Field>
          <Field label={t("access.initialPassword")}>
            <Input
              type="password"
              autoComplete="new-password"
              placeholder={t("access.tempPassword")}
              value={userForm.password}
              onChange={(e) => setUserForm({ ...userForm, password: e.target.value })}
            />
          </Field>
          <Field label={t("access.department")}>
            <Select
              value={userDepartment}
              disabled={departments.isLoading || !!departments.error}
              onChange={(event) => setUserDepartment(event.target.value)}
            >
              <option value="">{t("access.noDepartment")}</option>
              {(departments.data ?? []).map((row) => (
                <option key={row.id} value={row.id}>
                  {row.code} - {row.name}
                </option>
              ))}
            </Select>
          </Field>
          <Field label={t("access.jobTitle")}>
            <Input
              placeholder={t("access.jobTitle")}
              value={userJobTitle}
              onChange={(event) => setUserJobTitle(event.target.value)}
            />
          </Field>
          {departments.error && (
            <InlineError error={departments.error} onRetry={() => void departments.refetch()} />
          )}
          <div className="grid gap-1 text-sm sm:col-span-2">
            <span className="font-medium">{t("access.roles")}</span>
            <div className="grid gap-1">
              {(roles.data ?? []).map((row) => (
                <label key={row.id} className="flex items-center gap-2">
                  <Checkbox
                    checked={userRoles.includes(row.id)}
                    onChange={() =>
                      setUserRoles((current) =>
                        current.includes(row.id) ? current.filter((id) => id !== row.id) : [...current, row.id],
                      )
                    }
                  />
                  {row.code} - {row.name}
                </label>
              ))}
            </div>
          </div>
          <div className="flex items-end sm:col-span-2">
            <Button
              className="w-40"
              disabled={!userForm.email || userForm.password.length < 8 || createUser.isPending}
              onClick={() => createUser.mutate()}
            >
              {t("access.createUser")}
            </Button>
          </div>
        </div>
      </Section>

      <Section title={t("access.invite")}>
        <div id="invite-member" className="grid max-w-xl gap-3 sm:grid-cols-2">
          <Field label={t("access.inviteEmail")}>
            <Input
              type="email"
              placeholder={t("common.email")}
              value={invite.email}
              onChange={(e) => setInvite({ ...invite, email: e.target.value })}
            />
          </Field>
          <Field label={t("access.initialRole")}>
            <Select
              value={invite.initial_role_id}
              onChange={(e) => setInvite({ ...invite, initial_role_id: e.target.value })}
            >
              <option value="">{t("access.noInitialRole")}</option>
              {(roles.data ?? []).map((row) => (
                <option key={row.id} value={row.id}>
                  {humanizeCode(row.code)}
                </option>
              ))}
            </Select>
          </Field>
          <div className="flex items-end">
            <Button
              className="w-40"
              variant="secondary"
              disabled={inviteMutation.isPending}
              onClick={() => inviteMutation.mutate()}
            >
              {t("access.sendInvitation")}
            </Button>
          </div>
          {inviteToken && (
            <p className="flex flex-wrap items-center gap-2 text-sm text-muted sm:col-span-2">
              <span>{t("access.invitationToken")}</span>
              <CopyText
                value={inviteToken}
                className="min-w-0 max-w-full [&>span:first-child]:overflow-visible [&>span:first-child]:whitespace-normal [&>span:first-child]:break-all"
              />
            </p>
          )}
          {invitations.error && (
            <InlineError
              className="sm:col-span-2"
              error={invitations.error}
              onRetry={() => void invitations.refetch()}
            />
          )}

          {(invitations.data ?? []).length > 0 && (
            <ul className="grid gap-1 border-t border-line pt-2 text-sm sm:col-span-2">
              {(invitations.data ?? []).map((row) => (
                <li key={row.id} className="flex items-center justify-between gap-2">
                  <span className="truncate">{row.email}</span>
                  <Button
                    variant="ghost"
                    className="text-danger"
                    disabled={revokeInvitationMutation.isPending}
                    onClick={() => revokeInvitationMutation.mutate(row.id)}
                  >
                    {t("access.revoke")}
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </Section>

      <Section title={t("access.tenantSettings")}>
        <div className="grid gap-3">
          {tenantSettings.error ? (
            <ErrorState message={tenantSettings.error.message} onRetry={() => void tenantSettings.refetch()} />
          ) : (
            <DataTable
              storageKey="access-tenant-settings"
              caption={t("access.tenantSettings")}
              columns={[
                { key: "key", header: t("access.settingKey"), sortable: true },
                {
                  key: "value",
                  header: t("access.settingValue"),
                  render: (row) => (
                    <span className="text-xs text-muted">
                      {row.value && typeof row.value === "object" && !Array.isArray(row.value)
                        ? Object.entries(row.value as Record<string, unknown>)
                            .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : String(v)}`)
                            .join(" · ")
                        : String(row.value ?? "")}
                    </span>
                  ),
                },
                { key: "version", header: t("access.settingVersion"), sortable: true },
                {
                  key: "edit",
                  header: t("common.action"),
                  render: (row) => (
                    <Button
                      variant="ghost"
                      onClick={() =>
                        setSettingForm({
                          key: row.key,
                          value:
                            row.value && typeof row.value === "object" && !Array.isArray(row.value)
                              ? (row.value as Record<string, unknown>)
                              : { value: row.value },
                          valid: true,
                        })
                      }
                    >
                      {t("access.editSetting")}
                    </Button>
                  ),
                },
              ]}
              rows={tenantSettings.data ?? []}
              rowKey={(row) => row.key}
              loading={tenantSettings.isLoading}
              searchable
              emptyTitle={t("access.emptySettings")}
              emptyDescription={t("access.emptySettingsDesc")}
            />
          )}
          <div className="grid max-w-xl gap-2">
            <Field label={t("access.settingKey")}>
              <Input
                placeholder={t("access.settingKey")}
                value={settingForm.key}
                onChange={(event) => setSettingForm({ ...settingForm, key: event.target.value })}
              />
            </Field>
            <div className="grid gap-1">
              <span className="text-sm font-medium text-ink">{t("access.settingValue")}</span>
              <SettingEditor
                value={settingForm.value}
                onChange={(value, valid) => setSettingForm((s) => ({ ...s, value, valid }))}
              />
            </div>
            <Button
              className="w-40"
              variant="secondary"
              disabled={
                !settingForm.key ||
                !settingForm.valid ||
                saveSetting.isPending ||
                !(permissions.data ?? []).includes("tenancy.setting.update")
              }
              onClick={() => saveSetting.mutate()}
            >
              {t("access.saveSetting")}
            </Button>
          </div>
        </div>
      </Section>

      {canReadAudit && (
        <Section
          title={t("access.activity")}
          actions={
            <div className="grid gap-2 sm:grid-cols-2">
              <div className="w-full sm:w-48">
                <Field label={t("access.allActions")}>
                  <Select
                    aria-label={t("access.allActions")}
                    value={auditActionFilter}
                    onChange={(e) => setAuditActionFilter(e.target.value)}
                  >
                    <option value="">{t("access.allActions")}</option>
                    {[...new Set((auditLog.data ?? []).map((r) => r.action_code))].sort().map((code) => (
                      <option key={code} value={code}>
                        {humanizeCode(code)}
                      </option>
                    ))}
                  </Select>
                </Field>
              </div>
              <div className="w-full sm:w-40">
                <Field label={t("access.allResults")}>
                  <Select
                    aria-label={t("access.allResults")}
                    value={auditResultFilter}
                    onChange={(e) => setAuditResultFilter(e.target.value)}
                  >
                    <option value="">{t("access.allResults")}</option>
                    {[...new Set((auditLog.data ?? []).map((r) => r.result))].sort().map((code) => (
                      <option key={code} value={code}>
                        {humanizeCode(code)}
                      </option>
                    ))}
                  </Select>
                </Field>
              </div>
            </div>
          }
        >
          {auditLog.error ? (
            <ErrorState message={auditLog.error.message} onRetry={() => void auditLog.refetch()} />
          ) : (
            <DataTable
              storageKey="access-activity"
              caption={t("access.activity")}
              columns={[
                {
                  key: "performed_at",
                  header: t("access.when"),
                  sortable: true,
                  render: (row) => formatDateTime(row.performed_at),
                },
                { key: "action_code", header: t("access.action"), sortable: true },
                {
                  key: "result",
                  header: t("common.status"),
                  render: (row) => <StatusBadge status={row.result} />,
                },
                {
                  key: "actor_id",
                  header: t("access.actor"),
                  render: (row) => <span>{actorLabel(row.actor_id)}</span>,
                },
              ]}
              rows={(auditLog.data ?? []).filter((row) => (!auditActionFilter || row.action_code === auditActionFilter) && (!auditResultFilter || row.result === auditResultFilter))}
              rowKey={(row) => row.id}
              loading={auditLog.isLoading}
              searchable
              emptyTitle={t("access.emptyActivity")}
              emptyDescription={t("access.emptyActivityDesc")}
            />
          )}
        </Section>
      )}

      <Drawer
        open={detailMembership !== null}
        onClose={() => setDetailMembership(null)}
        title={t("access.userDetails")}
      >
        {userDetail.error ? (
          <InlineError error={userDetail.error} onRetry={() => void userDetail.refetch()} />
        ) : userDetail.data ? (
          <div className="grid gap-4">
            <div className="grid gap-1 text-sm">
              <span className="text-muted">{t("common.email")}</span>
              <span className="break-all font-medium text-ink">{userDetail.data.email ?? "—"}</span>
            </div>
            {userDetail.data.user_id && (
              <div className="grid gap-1 text-sm">
                <span className="text-muted">User ID</span>
                <CopyText value={userDetail.data.user_id} className="min-w-0 max-w-full" />
              </div>
            )}
            <div className="flex items-center gap-2 text-sm">
              <span className="text-muted">{t("common.status")}</span>
              <StatusBadge status={userDetail.data.status} />
            </div>
            <div className="grid gap-1 text-sm">
              <span className="text-muted">{t("access.department")}</span>
              <span>
                {(departments.data ?? []).find((row) => row.id === userDetail.data?.department_id)?.name ?? "—"}
              </span>
            </div>
            <div className="grid gap-1 text-sm">
              <span className="text-muted">{t("access.jobTitle")}</span>
              <span>{userDetail.data.job_title ?? "—"}</span>
            </div>
            <div className="grid gap-1 text-sm">
              <span className="text-muted">{t("access.roles")}</span>
              <span>
                {userDetail.data.roles
                  .map((id) => (roles.data ?? []).find((row) => row.id === id)?.code)
                  .filter((code): code is string => !!code)
                  .join(", ") || (roles.isLoading ? t("common.loading") : "—")}
              </span>
            </div>
            <Field label={t("common.name")}>
              <Input value={editName} onChange={(event) => setEditName(event.target.value)} />
            </Field>
            <Button
              className="w-40"
              disabled={saveUser.isPending || !editName.trim()}
              onClick={() => saveUser.mutate()}
            >
              {t("common.save")}
            </Button>
            <div className="grid gap-2 border-t border-line pt-3">
              <p className="text-sm font-medium">{t("access.resetPassword")}</p>
              <div className="grid items-end gap-3 sm:grid-cols-[minmax(0,18rem)_auto]">
                <Field label={t("access.newPassword")}>
                  <Input
                    type="password"
                    autoComplete="new-password"
                    placeholder={t("access.tempPassword")}
                    value={resetPassword}
                    onChange={(event) => setResetPassword(event.target.value)}
                  />
                </Field>
                <Button
                  variant="secondary"
                  disabled={resetPassword.length < 8 || resetUserPassword.isPending}
                  onClick={() => resetUserPassword.mutate(detailMembership!)}
                >
                  {t("access.reset")}
                </Button>
              </div>
            </div>
          </div>
        ) : null}
      </Drawer>

      <ConfirmDialog
        open={memberToSuspend !== null}
        title="Suspend membership?"
        description={`${memberToSuspend?.email ?? ""} will lose access to this tenant until reactivated. Active sessions will be revoked.`}
        confirmLabel={t("access.suspend")}
        confirmVariant="danger"
        busy={membershipStatus.isPending}
        onCancel={() => setMemberToSuspend(null)}
        onConfirm={() => {
          if (memberToSuspend) {
            membershipStatus.mutate(
              { id: memberToSuspend.id, status: "suspended" },
              { onSettled: () => setMemberToSuspend(null) },
            );
          }
        }}
      />
      <ConfirmDialog
        open={memberToRemove !== null}
        title={t("access.removeMemberTitle", { email: memberToRemove?.email ?? "" })}
        description={t("access.removeMemberDescription")}
        confirmLabel={t("access.remove")}
        confirmVariant="danger"
        busy={membershipStatus.isPending}
        onCancel={() => setMemberToRemove(null)}
        onConfirm={() => {
          if (memberToRemove) {
            membershipStatus.mutate(
              { id: memberToRemove.id, status: "removed" },
              { onSettled: () => setMemberToRemove(null) },
            );
          }
        }}
      />
    </div>
  );
}
