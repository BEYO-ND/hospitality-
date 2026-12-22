import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  createRole,
  inviteMember,
  listMemberships,
  listRoles,
  setMembershipRoles,
  setMembershipStatus,
  updateRole,
} from "../api";
import { InlineError } from "../components/feedback/inline-error";
import { Button } from "../components/ui/button";
import { ConfirmDialog } from "../components/ui/confirm-dialog";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";
import { DataTable } from "../components/ui/data-table";
import { toast } from "../components/ui/toast";
import { PageHeader, Section } from "../components/layout/page";
import { t } from "../i18n/messages";
import { scrollToSection } from "../lib/scroll-to-section";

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

  const roles = useQuery({ queryKey: ["roles"], queryFn: () => listRoles(token) });
  const memberships = useQuery({ queryKey: ["memberships"], queryFn: () => listMemberships(token) });
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["roles"] });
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

  const error = createRoleMutation.error ?? assignMutation.error ?? inviteMutation.error;

  function toggleRole(roleId: string) {
    setSelectedRoles((current) =>
      current.includes(roleId) ? current.filter((id) => id !== roleId) : [...current, roleId],
    );
  }

  return (
    <div className="grid gap-6">
      <PageHeader title={t("access.title")} subtitle={t("access.subtitle")} />
      {error && <InlineError error={error} />}

      <Section title={t("access.roles")}>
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
                <Button
                  variant="ghost"
                  disabled={roleStatus.isPending}
                  onClick={() =>
                    roleStatus.mutate({ id: row.id, status: row.status === "active" ? "inactive" : "active" })
                  }
                >
                  {row.status === "active" ? t("access.deactivateRole") : t("access.activateRole")}
                </Button>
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
            <Button variant="secondary" onClick={() => scrollToSection("new-role")}>
              {t("access.createRole")}
            </Button>
          }
        />
      </Section>

      <Section title={t("access.newRole")}>
        <div id="new-role" className="grid max-w-xl gap-3">
          <Input
            placeholder={t("common.code")}
            value={roleForm.code}
            onChange={(e) => setRoleForm({ ...roleForm, code: e.target.value })}
          />
          <Input
            placeholder={t("common.name")}
            value={roleForm.name}
            onChange={(e) => setRoleForm({ ...roleForm, name: e.target.value })}
          />
          <Button className="w-32" disabled={createRoleMutation.isPending} onClick={() => createRoleMutation.mutate()}>
            {t("access.createRole")}
          </Button>
        </div>
      </Section>

      <Section title={t("access.memberships")}>
        <DataTable
          storageKey="access-memberships"
          caption="Memberships"
          columns={[
            {
              key: "user_id",
              header: t("access.user"),
              render: (row) => (
                <span className="grid">
                  <span className="text-sm">{row.email ?? row.user_id}</span>
                  {row.display_name && <span className="text-xs text-muted">{row.display_name}</span>}
                </span>
              ),
            },
            { key: "status", header: "Status", render: (row) => <StatusBadge status={row.status} /> },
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
              key: "status_action",
              header: t("common.action"),
              render: (row) => (
                <span className="flex items-center gap-1">
                  <Button
                    variant="ghost"
                    disabled={membershipStatus.isPending}
                    onClick={() =>
                      membershipStatus.mutate({
                        id: row.id,
                        status: row.status === "active" ? "suspended" : "active",
                      })
                    }
                  >
                    {row.status === "active" ? t("access.suspend") : t("access.activate")}
                  </Button>
                  <Button
                    variant="ghost"
                    className="text-danger"
                    disabled={membershipStatus.isPending}
                    onClick={() => setMemberToRemove({ id: row.id, email: row.email ?? row.user_id })}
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
          emptyTitle={t("access.emptyMemberships")}
          emptyDescription={t("access.emptyMembershipsDesc")}
          emptyAction={
            <Button variant="secondary" onClick={() => scrollToSection("invite-member")}>
              {t("access.sendInvitation")}
            </Button>
          }
        />
      </Section>

      {selectedMembership && (
        <Section title={t("access.assignRoles")}>
          <div className="grid max-w-xl gap-3">
            <div className="grid gap-1 text-sm">
              {(roles.data ?? []).map((row) => (
                <label key={row.id} className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    className="accent-brand"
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
          </div>
        </Section>
      )}

      <Section title={t("access.invite")}>
        <div id="invite-member" className="grid max-w-xl gap-3">
          <Input
            placeholder={t("common.email")}
            value={invite.email}
            onChange={(e) => setInvite({ ...invite, email: e.target.value })}
          />
          <select
            aria-label={t("access.initialRole")}
            className="rounded-control border border-line bg-surface px-3 py-2 text-sm shadow-sm"
            value={invite.initial_role_id}
            onChange={(e) => setInvite({ ...invite, initial_role_id: e.target.value })}
          >
            <option value="">{t("access.noInitialRole")}</option>
            {(roles.data ?? []).map((row) => (
              <option key={row.id} value={row.id}>
                {row.code}
              </option>
            ))}
          </select>
          <Button
            className="w-40"
            variant="secondary"
            disabled={inviteMutation.isPending}
            onClick={() => inviteMutation.mutate()}
          >
            {t("access.sendInvitation")}
          </Button>
          {inviteToken && (
            <p className="text-sm text-muted">
              {t("access.invitationToken")} <code className="rounded bg-canvas px-1">{inviteToken}</code>
            </p>
          )}
        </div>
      </Section>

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
