import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, Plus, Loader2, Edit, Trash2, Users, MapPin } from "lucide-react";
import { useState } from "react";
import { listProperties, listOrganizations, listLegalEntities, listDepartments } from "../api";
import { Button } from "../components/ui/button";
import { DataTable } from "../components/ui/data-table";
import { PageHeader, Section } from "../components/layout/page";
import { StatusBadge } from "../components/ui/badge";
import { Modal } from "../components/ui/modal";
import { Field } from "../components/ui/field";
import { Input } from "../components/ui/input";
import { toast } from "../components/ui/toast";
import { EmptyState } from "../components/ui/empty-state";
import { ErrorState } from "../components/ui/error-state";
import { Skeleton } from "../components/ui/skeleton";
import { t } from "../i18n/messages";

interface Props {
  token: string;
}

type Tab = "properties" | "organizations" | "legal-entities" | "departments";

export function PropertyManagement({ token }: Props) {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<Tab>("properties");
  const [createModalOpen, setCreateModalOpen] = useState(false);

  const properties = useQuery({
    queryKey: ["properties"],
    queryFn: () => listProperties(token),
  });

  const organizations = useQuery({
    queryKey: ["organizations"],
    queryFn: () => listOrganizations(token),
    enabled: activeTab === "organizations",
  });

  const legalEntities = useQuery({
    queryKey: ["legal-entities"],
    queryFn: () => listLegalEntities(token),
    enabled: activeTab === "legal-entities",
  });

  const departments = useQuery({
    queryKey: ["departments"],
    queryFn: () => listDepartments(token),
    enabled: activeTab === "departments",
  });

  const tabs = [
    { id: "properties" as Tab, label: "Properties", icon: Building2 },
    { id: "organizations" as Tab, label: "Organizations", icon: MapPin },
    { id: "legal-entities" as Tab, label: "Legal Entities", icon: Users },
    { id: "departments" as Tab, label: "Departments", icon: Building2 },
  ];

  function renderContent() {
    switch (activeTab) {
      case "properties":
        return <PropertiesTable data={properties.data} isLoading={properties.isLoading} error={properties.error} onRetry={() => void properties.refetch()} />;
      case "organizations":
        return <OrganizationsTable data={organizations.data} isLoading={organizations.isLoading} error={organizations.error} onRetry={() => void organizations.refetch()} />;
      case "legal-entities":
        return <LegalEntitiesTable data={legalEntities.data} isLoading={legalEntities.isLoading} error={legalEntities.error} onRetry={() => void legalEntities.refetch()} />;
      case "departments":
        return <DepartmentsTable data={departments.data} isLoading={departments.isLoading} error={departments.error} onRetry={() => void departments.refetch()} />;
      default:
        return null;
    }
  }

  return (
    <div className="grid gap-6">
      <PageHeader title="Property Management" subtitle="Manage organizations, properties, and departments" />

      {/* Tabs */}
      <div className="flex gap-2 border-b border-line">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-2 px-4 py-2 text-sm font-medium transition-colors ${
              activeTab === tab.id
                ? "border-b-2 border-brand text-brand-strong"
                : "text-muted hover:text-ink"
            }`}
          >
            <tab.icon size={14} aria-hidden="true" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Content */}
      <Section title={tabs.find((t) => t.id === activeTab)?.label} actions={null}>
        {renderContent()}
      </Section>
    </div>
  );
}

function PropertiesTable({ data, isLoading, error, onRetry }: { data?: any[]; isLoading: boolean; error?: Error; onRetry: () => void }) {
  if (isLoading) {
    return <Skeleton className="h-64" />;
  }

  if (error) {
    return <ErrorState message={error.message} onRetry={onRetry} />;
  }

  if (!data || data.length === 0) {
    return <EmptyState title="No properties" description="Create your first property to get started" />;
  }

  return (
    <DataTable
      columns={[
        { key: "code", label: "Code" },
        { key: "name", label: "Name" },
        { key: "property_type", label: "Type" },
        { key: "status", label: "Status" },
      ]}
      data={data}
    />
  );
}

function OrganizationsTable({ data, isLoading, error, onRetry }: { data?: any[]; isLoading: boolean; error?: Error; onRetry: () => void }) {
  if (isLoading) {
    return <Skeleton className="h-64" />;
  }

  if (error) {
    return <ErrorState message={error.message} onRetry={onRetry} />;
  }

  if (!data || data.length === 0) {
    return <EmptyState title="No organizations" description="Create your first organization to get started" />;
  }

  return (
    <DataTable
      columns={[
        { key: "code", label: "Code" },
        { key: "name", label: "Name" },
        { key: "organization_type", label: "Type" },
        { key: "status", label: "Status" },
      ]}
      data={data}
    />
  );
}

function LegalEntitiesTable({ data, isLoading, error, onRetry }: { data?: any[]; isLoading: boolean; error?: Error; onRetry: () => void }) {
  if (isLoading) {
    return <Skeleton className="h-64" />;
  }

  if (error) {
    return <ErrorState message={error.message} onRetry={onRetry} />;
  }

  if (!data || data.length === 0) {
    return <EmptyState title="No legal entities" description="Create your first legal entity to get started" />;
  }

  return (
    <DataTable
      columns={[
        { key: "code", label: "Code" },
        { key: "legal_name", label: "Legal Name" },
        { key: "status", label: "Status" },
      ]}
      data={data}
    />
  );
}

function DepartmentsTable({ data, isLoading, error, onRetry }: { data?: any[]; isLoading: boolean; error?: Error; onRetry: () => void }) {
  if (isLoading) {
    return <Skeleton className="h-64" />;
  }

  if (error) {
    return <ErrorState message={error.message} onRetry={onRetry} />;
  }

  if (!data || data.length === 0) {
    return <EmptyState title="No departments" description="Create your first department to get started" />;
  }

  return (
    <DataTable
      columns={[
        { key: "code", label: "Code" },
        { key: "name", label: "Name" },
        { key: "property_name", label: "Property" },
        { key: "status", label: "Status" },
      ]}
      data={data}
    />
  );
}
