import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, Plus, Users, MapPin, BedDouble } from "lucide-react";
import { useEffect, useState } from "react";
import {
  createDepartment,
  createLegalEntity,
  createOrganization,
  createProperty,
  createAccommodationCategory,
  createAccommodationUnit,
  setupPropertyFinance,
  listAccommodationCategories,
  listAccommodationUnits,
  listProperties,
  listOrganizations,
  listLegalEntities,
  listDepartments,
} from "../api";
import { DataTable } from "../components/ui/data-table";
import { Button } from "../components/ui/button";
import { Modal } from "../components/ui/modal";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { Select } from "../components/ui/select";
import { toast } from "../components/ui/toast";
import { PageHeader, Section } from "../components/layout/page";
import { EmptyState } from "../components/feedback/empty-state";
import { ErrorState } from "../components/feedback/error-state";
import { InlineError } from "../components/feedback/inline-error";
import { Skeleton } from "../components/ui/skeleton";
import { StatusBadge } from "../components/ui/badge";
import { useHashParam } from "../lib/use-hash-route";
import { useUnsavedChanges } from "../lib/use-unsaved-changes";

interface Props {
  token: string;
}

const TAB_IDS = ["properties", "organizations", "legal-entities", "departments", "room-categories", "rooms", "finance-setup"] as const;
type Tab = (typeof TAB_IDS)[number];

function initialForm() {
  return { code: "", name: "", organization_id: "", property_id: "", accommodation_category_id: "", organization_type: "operating", property_type: "hotel", department_type: "operations", timezone: "UTC", legal_name: "", legal_entity_id: "", effective_from: new Date().toISOString().slice(0, 10), book_code: "MAIN", book_name: "Main operational book" };
}

export function PropertyManagement({ token }: Props) {
  const queryClient = useQueryClient();
  const [tabParam, setTabParam] = useHashParam("tab", "properties");
  const activeTab: Tab = (TAB_IDS as readonly string[]).includes(tabParam) ? (tabParam as Tab) : "properties";
  const setActiveTab = (next: Tab) => setTabParam(next);
  const [createOpen, setCreateOpen] = useState(false);
  const [form, setForm] = useState(initialForm);
  useUnsavedChanges(
    createOpen && (
      form.code.trim() !== "" ||
      form.name.trim() !== "" ||
      form.legal_name.trim() !== ""
    ),
  );

  useEffect(() => {
    setForm(initialForm());
    setCreateOpen(false);
  }, [activeTab]);

  const properties = useQuery({
    queryKey: ["properties"],
    queryFn: () => listProperties(token),
  });

  const organizations = useQuery({
    queryKey: ["organizations"],
    queryFn: () => listOrganizations(token),
    enabled: activeTab === "organizations" || activeTab === "legal-entities" || activeTab === "properties",
  });

  const legalEntities = useQuery({
    queryKey: ["legal-entities"],
    queryFn: () => listLegalEntities(token),
    enabled: activeTab === "legal-entities" || activeTab === "finance-setup",
  });

  const roomCategories = useQuery({
    queryKey: ["accommodation-categories"],
    queryFn: () => listAccommodationCategories(token),
    enabled: activeTab === "room-categories" || activeTab === "rooms",
  });

  const rooms = useQuery({
    queryKey: ["accommodation-units"],
    queryFn: () => listAccommodationUnits(token),
    enabled: activeTab === "rooms",
  });

  const departments = useQuery({
    queryKey: ["departments"],
    queryFn: () => listDepartments(token),
    enabled: activeTab === "departments",
  });

  const createRecord = useMutation({
    mutationFn: async () => {
      if (activeTab === "organizations") {
        return createOrganization(token, { code: form.code, name: form.name, organization_type: form.organization_type });
      }
      if (activeTab === "legal-entities") {
        return createLegalEntity(token, { organization_id: form.organization_id, code: form.code, legal_name: form.legal_name || form.name });
      }
      if (activeTab === "properties") {
        return createProperty(token, { organization_id: form.organization_id, code: form.code, name: form.name, property_type: form.property_type, timezone: form.timezone });
      }
      if (activeTab === "room-categories") {
        return createAccommodationCategory(token, { property_id: form.property_id, code: form.code, name: form.name, category_type: "room" });
      }
      if (activeTab === "finance-setup") {
        return setupPropertyFinance(token, form.property_id, {
          property_id: form.property_id,
          legal_entity_id: form.legal_entity_id,
          effective_from: form.effective_from,
          accounting_book_code: form.book_code,
          accounting_book_name: form.book_name,
        });
      }
      if (activeTab === "rooms") {
        return createAccommodationUnit(token, { property_id: form.property_id, accommodation_category_id: form.accommodation_category_id, code: form.code, name: form.name || undefined });
      }
      return createDepartment(token, form.property_id, { code: form.code, name: form.name, department_type: form.department_type });
    },
    onSuccess: () => {
      const next = activeTab === "properties" ? " Next: add room categories and rooms." : activeTab === "room-categories" ? " Next: add rooms." : activeTab === "organizations" ? " Next: create legal entities and properties." : "";
      toast(`Record created.${next}`, "success");
      setCreateOpen(false);
      setForm(initialForm());
      void queryClient.invalidateQueries();
    },
    onError: (error: Error) => toast(error.message, "error"),
  });

  const tabs = [
    { id: "properties" as Tab, label: "Properties", icon: Building2 },
    { id: "organizations" as Tab, label: "Organizations", icon: MapPin },
    { id: "legal-entities" as Tab, label: "Legal Entities", icon: Users },
    { id: "departments" as Tab, label: "Departments", icon: Building2 },
    { id: "room-categories" as Tab, label: "Room Categories", icon: BedDouble },
    { id: "rooms" as Tab, label: "Rooms", icon: BedDouble },
    { id: "finance-setup" as Tab, label: "Finance Setup", icon: Building2 },
  ];

  function renderContent() {
    switch (activeTab) {
      case "properties":
        return <PropertiesTable data={properties.data} isLoading={properties.isLoading} error={properties.error} onRetry={() => void properties.refetch()} onCreate={() => setCreateOpen(true)} />;
      case "organizations":
        return <OrganizationsTable data={organizations.data} isLoading={organizations.isLoading} error={organizations.error} onRetry={() => void organizations.refetch()} onCreate={() => setCreateOpen(true)} />;
      case "legal-entities":
        return <LegalEntitiesTable data={legalEntities.data} isLoading={legalEntities.isLoading} error={legalEntities.error} onRetry={() => void legalEntities.refetch()} onCreate={() => setCreateOpen(true)} />;
      case "departments":
        return (
          <div className="grid gap-3">
            {properties.error && <InlineError error={properties.error} onRetry={() => void properties.refetch()} />}
            <DepartmentsTable data={departments.data} properties={properties.data} isLoading={departments.isLoading || properties.isLoading} error={departments.error} onRetry={() => void departments.refetch()} onCreate={() => setCreateOpen(true)} />
          </div>
        );
      case "room-categories":
        return <RoomCategoriesTable data={roomCategories.data} isLoading={roomCategories.isLoading} error={roomCategories.error} onRetry={() => void roomCategories.refetch()} onCreate={() => setCreateOpen(true)} />;
      case "rooms":
        return <RoomsTable data={rooms.data} isLoading={rooms.isLoading} error={rooms.error} onRetry={() => void rooms.refetch()} onCreate={() => setCreateOpen(true)} />;
      case "finance-setup":
        return (
          <div className="grid gap-3">
            {properties.error && <InlineError error={properties.error} onRetry={() => void properties.refetch()} />}
            {legalEntities.error && <InlineError error={legalEntities.error} onRetry={() => void legalEntities.refetch()} />}
            <EmptyState title="Finance setup" description="Use Create to link a primary legal entity and active operational accounting book to a property." action={<Button onClick={() => setCreateOpen(true)}>Set up property finance</Button>} />
          </div>
        );
      default:
        return null;
    }
  }

  return (
    <div className="grid gap-6">
      <PageHeader
        title="Property Management"
        subtitle="Manage organizations, properties, and departments"
        actions={
          <Button onClick={() => setCreateOpen(true)}>
            <Plus size={16} aria-hidden="true" />
            Create
          </Button>
        }
      />

      {/* Tabs */}
      <div role="tablist" aria-label="Property management sections" className="-mx-1 flex gap-2 overflow-x-auto border-b border-line px-1">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={activeTab === tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex min-h-11 shrink-0 items-center gap-2 whitespace-nowrap border-b-2 px-4 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand ${
              activeTab === tab.id
                ? "border-brand text-brand-strong"
                : "border-transparent text-muted hover:text-ink"
            }`}
          >
            <tab.icon size={14} aria-hidden="true" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Content */}
      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title={`Create ${tabs.find((tab) => tab.id === activeTab)?.label.toLowerCase() ?? "record"}`}>
        <form
          className="grid gap-4"
          onSubmit={(event) => {
            event.preventDefault();
            createRecord.mutate();
          }}
        >
          {activeTab !== "departments" && activeTab !== "organizations" && activeTab !== "room-categories" && activeTab !== "rooms" && activeTab !== "finance-setup" && (
            <Field label="Organization">
              <Select value={form.organization_id} onChange={(event) => setForm((value) => ({ ...value, organization_id: event.target.value }))} required disabled={(organizations.data ?? []).length === 0}>
                <option value="">{(organizations.data ?? []).length === 0 ? "No organizations available" : "Choose organization"}</option>
                {(organizations.data ?? []).map((organization) => (
                  <option key={organization.id} value={organization.id}>{organization.code} - {organization.name}</option>
                ))}
              </Select>
              {(organizations.data ?? []).length === 0 && <p className="text-xs text-muted">Create an organization first from the Organizations tab.</p>}
            </Field>
          )}
          {(activeTab === "departments" || activeTab === "room-categories" || activeTab === "rooms" || activeTab === "finance-setup") && (
            <Field label="Property">
              <Select value={form.property_id} onChange={(event) => setForm((value) => ({ ...value, property_id: event.target.value }))} required disabled={(properties.data ?? []).length === 0}>
                <option value="">{(properties.data ?? []).length === 0 ? "No properties available" : "Choose property"}</option>
                {(properties.data ?? []).map((property) => (
                  <option key={property.id} value={property.id}>{property.code} - {property.name}</option>
                ))}
              </Select>
              {(properties.data ?? []).length === 0 && <p className="text-xs text-muted">Create a property first from the Properties tab.</p>}
            </Field>
          )}
          {activeTab === "finance-setup" && (
            <>
              <Field label="Primary legal entity">
                <Select value={form.legal_entity_id} onChange={(event) => setForm((value) => ({ ...value, legal_entity_id: event.target.value }))} required disabled={(legalEntities.data ?? []).length === 0}>
                  <option value="">{(legalEntities.data ?? []).length === 0 ? "No legal entities available" : "Choose legal entity"}</option>
                  {(legalEntities.data ?? []).map((entity) => (
                    <option key={entity.id} value={entity.id}>{entity.code} - {entity.legal_name}</option>
                  ))}
                </Select>
                {(legalEntities.data ?? []).length === 0 && <p className="text-xs text-muted">Create a legal entity first from the Legal Entities tab.</p>}
              </Field>
              <Field label="Effective from">
                <Input type="date" value={form.effective_from} onChange={(event) => setForm((value) => ({ ...value, effective_from: event.target.value }))} required />
              </Field>
              <Field label="Accounting book code">
                <Input value={form.book_code} onChange={(event) => setForm((value) => ({ ...value, book_code: event.target.value }))} required />
              </Field>
              <Field label="Accounting book name">
                <Input value={form.book_name} onChange={(event) => setForm((value) => ({ ...value, book_name: event.target.value }))} required />
              </Field>
            </>
          )}
          {activeTab !== "legal-entities" && activeTab !== "finance-setup" && (
            <Field label="Name">
              <Input value={form.name} onChange={(event) => setForm((value) => ({ ...value, name: event.target.value }))} required />
            </Field>
          )}
          {activeTab === "legal-entities" && (
            <Field label="Legal name">
              <Input value={form.legal_name} onChange={(event) => setForm((value) => ({ ...value, legal_name: event.target.value }))} required />
            </Field>
          )}
          {activeTab !== "finance-setup" && <Field label="Code">
            <Input value={form.code} onChange={(event) => setForm((value) => ({ ...value, code: event.target.value }))} required />
          </Field>}
          {activeTab === "organizations" && (
            <Field label="Organization type">
              <Select value={form.organization_type} onChange={(event) => setForm((value) => ({ ...value, organization_type: event.target.value }))}>
                <option value="operating">Operating</option>
                <option value="group">Group</option>
                <option value="company">Company</option>
              </Select>
            </Field>
          )}
          {activeTab === "properties" && (
            <>
              <Field label="Property type">
                <Select value={form.property_type} onChange={(event) => setForm((value) => ({ ...value, property_type: event.target.value }))}>
                  <option value="hotel">Hotel</option>
                  <option value="resort">Resort</option>
                  <option value="apartment">Apartment</option>
                </Select>
              </Field>
              <Field label="Timezone">
                <Input value={form.timezone} onChange={(event) => setForm((value) => ({ ...value, timezone: event.target.value }))} required />
              </Field>
            </>
          )}
          {activeTab === "rooms" && (
            <Field label="Room category">
              <Select value={form.accommodation_category_id} onChange={(event) => setForm((value) => ({ ...value, accommodation_category_id: event.target.value }))} required>
                <option value="">Choose room category</option>
                {(roomCategories.data ?? []).filter((category) => !form.property_id || category.property_id === form.property_id).map((category) => (
                  <option key={category.id} value={category.id}>{category.code} - {category.name}</option>
                ))}
              </Select>
            </Field>
          )}
          {activeTab === "departments" && (
            <Field label="Department type">
              <Select value={form.department_type} onChange={(event) => setForm((value) => ({ ...value, department_type: event.target.value }))} required>
                <option value="operations">Operations</option>
                <option value="front_office">Front office</option>
                <option value="housekeeping">Housekeeping</option>
                <option value="food_and_beverage">Food &amp; beverage</option>
                <option value="finance">Finance</option>
                <option value="sales_and_marketing">Sales &amp; marketing</option>
                <option value="engineering">Engineering</option>
                <option value="hr">Human resources</option>
              </Select>
            </Field>
          )}
          {createRecord.error && <InlineError error={createRecord.error} />}
          <div className="flex flex-wrap justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setCreateOpen(false)}>Cancel</Button>
            <Button type="submit" disabled={createRecord.isPending}>{createRecord.isPending ? "Creating..." : "Create"}</Button>
          </div>
        </form>
      </Modal>

      <Section title={tabs.find((t) => t.id === activeTab)?.label} actions={null}>
        {renderContent()}
      </Section>
    </div>
  );
}

type TableRow = { id: string };
function PropertiesTable<T extends TableRow>({ data, isLoading, error, onRetry, onCreate }: { data?: T[]; isLoading: boolean; error?: Error | null; onRetry: () => void; onCreate: () => void }) {
  if (isLoading) {
    return <Skeleton className="h-64" />;
  }

  if (error) {
    return <ErrorState message={error.message} onRetry={onRetry} />;
  }

  if (!data || data.length === 0) {
    return <EmptyState title="No properties" description="Create your first property to get started" action={<Button onClick={onCreate}>Create property</Button>} />;
  }

  return (
    <DataTable
      columns={[
        { key: "code", header: "Code" },
        { key: "name", header: "Name" },
        { key: "property_type", header: "Type", render: (row) => String((row as { property_type?: string }).property_type ?? "—").replaceAll("_", " ") },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={String((row as { status?: string }).status ?? "")} /> },
      ]}
      rows={data}
      rowKey={(row) => row.id}
    />
  );
}

function OrganizationsTable<T extends TableRow>({ data, isLoading, error, onRetry, onCreate }: { data?: T[]; isLoading: boolean; error?: Error | null; onRetry: () => void; onCreate: () => void }) {
  if (isLoading) {
    return <Skeleton className="h-64" />;
  }

  if (error) {
    return <ErrorState message={error.message} onRetry={onRetry} />;
  }

  if (!data || data.length === 0) {
    return <EmptyState title="No organizations" description="Create your first organization to get started" action={<Button onClick={onCreate}>Create organization</Button>} />;
  }

  return (
    <DataTable
      columns={[
        { key: "code", header: "Code" },
        { key: "name", header: "Name" },
        { key: "organization_type", header: "Type", render: (row) => String((row as { organization_type?: string }).organization_type ?? "—").replaceAll("_", " ") },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={String((row as { status?: string }).status ?? "")} /> },
      ]}
      rows={data}
      rowKey={(row) => row.id}
    />
  );
}

function LegalEntitiesTable<T extends TableRow>({ data, isLoading, error, onRetry, onCreate }: { data?: T[]; isLoading: boolean; error?: Error | null; onRetry: () => void; onCreate: () => void }) {
  if (isLoading) {
    return <Skeleton className="h-64" />;
  }

  if (error) {
    return <ErrorState message={error.message} onRetry={onRetry} />;
  }

  if (!data || data.length === 0) {
    return <EmptyState title="No legal entities" description="Create your first legal entity to get started" action={<Button onClick={onCreate}>Create legal entity</Button>} />;
  }

  return (
    <DataTable
      columns={[
        { key: "code", header: "Code" },
        { key: "legal_name", header: "Legal Name" },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={String((row as { status?: string }).status ?? "")} /> },
      ]}
      rows={data}
      rowKey={(row) => row.id}
    />
  );
}

function RoomCategoriesTable<T extends TableRow>({ data, isLoading, error, onRetry, onCreate }: { data?: T[]; isLoading: boolean; error?: Error | null; onRetry: () => void; onCreate: () => void }) {
  if (isLoading) return <Skeleton className="h-64" />;
  if (error) return <ErrorState message={error.message} onRetry={onRetry} />;
  if (!data || data.length === 0) return <EmptyState title="No room categories" description="Create a room category before adding rooms" action={<Button onClick={onCreate}>Create room category</Button>} />;
  return (
    <DataTable
      columns={[
        { key: "code", header: "Code" },
        { key: "name", header: "Category" },
        { key: "category_type", header: "Type", render: (row) => String((row as { category_type?: string }).category_type ?? "—").replaceAll("_", " ") },
      ]}
      rows={data}
      rowKey={(row) => row.id}
    />
  );
}

function RoomsTable<T extends TableRow>({ data, isLoading, error, onRetry, onCreate }: { data?: T[]; isLoading: boolean; error?: Error | null; onRetry: () => void; onCreate: () => void }) {
  if (isLoading) return <Skeleton className="h-64" />;
  if (error) return <ErrorState message={error.message} onRetry={onRetry} />;
  if (!data || data.length === 0) return <EmptyState title="No rooms" description="Create the first room for this property" action={<Button onClick={onCreate}>Create room</Button>} />;
  return (
    <DataTable
      columns={[
        { key: "code", header: "Room" },
        { key: "name", header: "Name" },
        { key: "status", header: "Status", render: (row) => <StatusBadge status={String((row as { status?: string }).status ?? "")} /> },
      ]}
      rows={data}
      rowKey={(row) => row.id}
    />
  );
}

function DepartmentsTable<T extends TableRow & { property_id?: string }>({ data, properties, isLoading, error, onRetry, onCreate }: { data?: T[]; properties?: Array<{ id: string; name: string }>; isLoading: boolean; error?: Error | null; onRetry: () => void; onCreate: () => void }) {
  if (isLoading) {
    return <Skeleton className="h-64" />;
  }

  if (error) {
    return <ErrorState message={error.message} onRetry={onRetry} />;
  }

  if (!data || data.length === 0) {
    return <EmptyState title="No departments" description="Create your first department to get started" action={<Button onClick={onCreate}>Create department</Button>} />;
  }

  return (
    <DataTable
      columns={[
        { key: "code", header: "Code" },
        { key: "name", header: "Name" },
        {
          key: "property_name",
          header: "Property",
          render: (row) => properties?.find((property) => property.id === row.property_id)?.name ?? "—",
        },
      ]}
      rows={data}
      rowKey={(row) => row.id}
    />
  );
}
