import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, test, vi } from "vitest";
import {
  createProperty,
  listDepartments,
  listLegalEntities,
  listOrganizations,
  listProperties,
} from "../api";
import { PropertyManagement } from "./PropertyManagement";

vi.mock("../api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../api")>();
  return {
    ...actual,
    listProperties: vi.fn(),
    listOrganizations: vi.fn(),
    listLegalEntities: vi.fn(),
    listDepartments: vi.fn(),
    createOrganization: vi.fn(),
    createLegalEntity: vi.fn(),
    createProperty: vi.fn(),
    createDepartment: vi.fn(),
  };
});

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <PropertyManagement token="test-token" />
    </QueryClientProvider>,
  );
}

describe("PropertyManagement", () => {
  beforeEach(() => {
    vi.mocked(listProperties).mockResolvedValue([
      { id: "property-1", code: "P1", name: "Grand Horizon", property_type: "hotel", status: "active" },
    ]);
    vi.mocked(listOrganizations).mockResolvedValue([
      { id: "organization-1", code: "GH", name: "Grand Horizon Group", organization_type: "group", status: "active" },
    ]);
    vi.mocked(listLegalEntities).mockResolvedValue([]);
    vi.mocked(listDepartments).mockResolvedValue([]);
    vi.mocked(createProperty).mockResolvedValue({ id: "property-2", code: "P2", name: "Riverside Hotel" });
  });

  test("creates a property with named organization selection", async () => {
    renderPage();

    fireEvent.click(await screen.findByRole("button", { name: "Create" }));
    const dialog = await screen.findByRole("dialog");

    fireEvent.change(within(dialog).getByLabelText("Organization"), { target: { value: "organization-1" } });
    fireEvent.change(within(dialog).getByLabelText("Name"), { target: { value: "Riverside Hotel" } });
    fireEvent.change(within(dialog).getByLabelText("Code"), { target: { value: "P2" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Create" }));

    await waitFor(() => {
      expect(createProperty).toHaveBeenCalledWith("test-token", {
        organization_id: "organization-1",
        code: "P2",
        name: "Riverside Hotel",
        property_type: "hotel",
        timezone: "UTC",
      });
    });
  });
});
