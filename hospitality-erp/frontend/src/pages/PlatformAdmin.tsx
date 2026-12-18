import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  createPlatformTenant,
  grantPlatformAdmin,
  listPlatformAdmins,
  listPlatformTenants,
  setPlatformAdminStatus,
  updatePlatformTenant,
} from "../api";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { StatusBadge } from "../components/ui/badge";

interface Props {
  token: string;
}

const emptyTenant = { code: "", name: "", region_code: "eu-west", currency_code: "EUR", timezone: "UTC" };

export function PlatformAdmin({ token }: Props) {
  const queryClient = useQueryClient();
  const [tenantForm, setTenantForm] = useState(emptyTenant);
  const [selectedTenant, setSelectedTenant] = useState<string | null>(null);
  const [tenantName, setTenantName] = useState("");
  const [tenantStatus, setTenantStatus] = useState("active");
  const [adminUserId, setAdminUserId] = useState("");

  const tenants = useQuery({ queryKey: ["platform-tenants"], queryFn: () => listPlatformTenants(token) });
  const admins = useQuery({ queryKey: ["platform-admins"], queryFn: () => listPlatformAdmins(token) });
  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["platform-tenants"] });
    void queryClient.invalidateQueries({ queryKey: ["platform-admins"] });
  };

  const createTenant = useMutation({
    mutationFn: () => createPlatformTenant(token, tenantForm),
    onSuccess: () => {
      setTenantForm(emptyTenant);
      invalidate();
    },
  });
  const updateTenant = useMutation({
    mutationFn: () =>
      updatePlatformTenant(token, selectedTenant!, {
        name: tenantName || undefined,
        status: tenantStatus || undefined,
      }),
    onSuccess: invalidate,
  });
  const grantAdmin = useMutation({
    mutationFn: () => grantPlatformAdmin(token, adminUserId),
    onSuccess: () => {
      setAdminUserId("");
      invalidate();
    },
  });
  const setAdminStatus = useMutation({
    mutationFn: ({ userId, status }: { userId: string; status: string }) =>
      setPlatformAdminStatus(token, userId, status),
    onSuccess: invalidate,
  });

  const error = createTenant.error ?? updateTenant.error ?? grantAdmin.error ?? setAdminStatus.error;
  const forbidden = tenants.error ?? admins.error;

  return (
    <section className="grid gap-6">
      <h2 className="text-lg font-semibold">Platform administration</h2>
      {(error || forbidden) && <p className="text-sm text-red-700">{(error ?? forbidden)!.message}</p>}

      <div>
        <h3 className="mb-1 text-base font-semibold">Tenants</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">Code</th>
              <th className="py-2 pr-3">Name</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2 pr-3">Region</th>
              <th className="py-2">Select</th>
            </tr>
          </thead>
          <tbody>
            {(tenants.data ?? []).map((row) => (
              <tr key={row.id} className={`border-b border-gray-100 ${selectedTenant === row.id ? "bg-blue-50" : ""}`}>
                <td className="py-2 pr-3 font-mono">{row.code}</td>
                <td className="py-2 pr-3">{row.name}</td>
                <td className="py-2 pr-3">
                  <StatusBadge status={row.status} />
                </td>
                <td className="py-2 pr-3">{row.region_code}</td>
                <td className="py-2">
                  <Button
                    variant="ghost"
                    onClick={() => {
                      setSelectedTenant(row.id);
                      setTenantName(row.name);
                      setTenantStatus(row.status);
                    }}
                  >
                    {selectedTenant === row.id ? "Selected" : "Select"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid max-w-xl gap-3">
        <h3 className="text-base font-semibold">New tenant</h3>
        <Input
          placeholder="Code"
          value={tenantForm.code}
          onChange={(e) => setTenantForm({ ...tenantForm, code: e.target.value })}
        />
        <Input
          placeholder="Name"
          value={tenantForm.name}
          onChange={(e) => setTenantForm({ ...tenantForm, name: e.target.value })}
        />
        <Input
          placeholder="Region"
          value={tenantForm.region_code}
          onChange={(e) => setTenantForm({ ...tenantForm, region_code: e.target.value })}
        />
        <Input
          placeholder="Currency"
          value={tenantForm.currency_code}
          onChange={(e) => setTenantForm({ ...tenantForm, currency_code: e.target.value })}
        />
        <Input
          placeholder="Timezone"
          value={tenantForm.timezone}
          onChange={(e) => setTenantForm({ ...tenantForm, timezone: e.target.value })}
        />
        <Button className="w-40" disabled={createTenant.isPending} onClick={() => createTenant.mutate()}>
          Create tenant
        </Button>
      </div>

      {selectedTenant && (
        <div className="grid max-w-xl gap-3">
          <h3 className="text-base font-semibold">Selected tenant</h3>
          <Input placeholder="Name" value={tenantName} onChange={(e) => setTenantName(e.target.value)} />
          <select
            className="rounded-md border border-gray-300 bg-white px-3 py-2 text-sm shadow-sm"
            value={tenantStatus}
            onChange={(e) => setTenantStatus(e.target.value)}
          >
            <option value="trial">trial</option>
            <option value="active">active</option>
            <option value="suspended">suspended</option>
            <option value="cancelled">cancelled</option>
          </select>
          <Button
            className="w-40"
            variant="secondary"
            onClick={() => updateTenant.mutate()}
            disabled={updateTenant.isPending}
          >
            Update tenant
          </Button>
        </div>
      )}

      <div>
        <h3 className="mb-1 text-base font-semibold">Platform administrators</h3>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-gray-200 text-left text-gray-600">
              <th className="py-2 pr-3">User</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2">Actions</th>
            </tr>
          </thead>
          <tbody>
            {(admins.data ?? []).map((row) => (
              <tr key={row.id} className="border-b border-gray-100">
                <td className="py-2 pr-3 font-mono text-xs">{row.user_id}</td>
                <td className="py-2 pr-3">
                  <StatusBadge status={row.status} />
                </td>
                <td className="py-2">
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
                    {row.status === "active" ? "Suspend" : "Activate"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="flex max-w-xl flex-wrap items-end gap-2">
        <Input placeholder="User ID to grant" value={adminUserId} onChange={(e) => setAdminUserId(e.target.value)} />
        <Button variant="secondary" onClick={() => grantAdmin.mutate()} disabled={grantAdmin.isPending}>
          Grant platform admin
        </Button>
      </div>
    </section>
  );
}
