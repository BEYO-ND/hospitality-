import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { createRole, inviteMember, listMemberships, listRoles, setMembershipRoles } from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";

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
    onSuccess: () => {
      setRoleForm({ code: "", name: "" });
      invalidate();
    },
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

  const error = createRoleMutation.error ?? assignMutation.error ?? inviteMutation.error;

  function toggleRole(roleId: string) {
    setSelectedRoles((current) =>
      current.includes(roleId) ? current.filter((id) => id !== roleId) : [...current, roleId],
    );
  }

  return (
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">Access</h2>
      {error && <p className="text-sm text-red-700">{error.message}</p>}

      <div>
        <h3 className="mb-1 text-base font-semibold">Roles</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Code</th>
              <th className="py-2 pr-3">Name</th>
              <th className="py-2">Status</th>
            </tr>
          </thead>
          <tbody>
            {(roles.data ?? []).map((row) => (
              <tr key={row.id} className="border-b border-gray-100">
                <td className="py-2 pr-3 font-mono">{row.code}</td>
                <td className="py-2 pr-3">{row.name}</td>
                <td className="py-2">
                  <StatusBadge status={row.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">New role</h3>
        <Input
          placeholder="Code"
          value={roleForm.code}
          onChange={(e) => setRoleForm({ ...roleForm, code: e.target.value })}
        />
        <Input
          placeholder="Name"
          value={roleForm.name}
          onChange={(e) => setRoleForm({ ...roleForm, name: e.target.value })}
        />
        <Button className="w-32" disabled={createRoleMutation.isPending} onClick={() => createRoleMutation.mutate()}>
          Create role
        </Button>
      </div>

      <div>
        <h3 className="mb-1 text-base font-semibold">Memberships</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">User</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2">Select</th>
            </tr>
          </thead>
          <tbody>
            {(memberships.data ?? []).map((row) => (
              <tr
                key={row.id}
                className={`border-b border-gray-100 ${selectedMembership === row.id ? "bg-blue-50" : ""}`}
              >
                <td className="py-2 pr-3 font-mono text-xs">{row.user_id}</td>
                <td className="py-2 pr-3">
                  <StatusBadge status={row.status} />
                </td>
                <td className="py-2">
                  <Button
                    variant="ghost"
                    onClick={() => {
                      setSelectedMembership(row.id);
                      setSelectedRoles([]);
                    }}
                  >
                    {selectedMembership === row.id ? "Selected" : "Select"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selectedMembership && (
        <div className="grid max-w-xl gap-3">
          <h3 className="text-base font-semibold">Assign roles to the selected membership</h3>
          <div className="grid gap-1 text-sm">
            {(roles.data ?? []).map((row) => (
              <label key={row.id} className="flex items-center gap-2">
                <input type="checkbox" checked={selectedRoles.includes(row.id)} onChange={() => toggleRole(row.id)} />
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
            Save roles
          </Button>
        </div>
      )}

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">Invite a member</h3>
        <Input
          placeholder="Email"
          value={invite.email}
          onChange={(e) => setInvite({ ...invite, email: e.target.value })}
        />
        <select
          className="rounded-md border border-gray-300 bg-white px-3 py-2 text-sm shadow-sm"
          value={invite.initial_role_id}
          onChange={(e) => setInvite({ ...invite, initial_role_id: e.target.value })}
        >
          <option value="">No initial role</option>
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
          Send invitation
        </Button>
        {inviteToken && (
          <p className="text-sm text-gray-600">
            Invitation token (shown once): <code className="rounded bg-gray-100 px-1">{inviteToken}</code>
          </p>
        )}
      </div>
    </section>
  );
}
