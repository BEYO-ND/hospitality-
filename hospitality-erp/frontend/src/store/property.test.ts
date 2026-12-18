import { usePropertyStore } from "./property";

afterEach(() => {
  usePropertyStore.setState({ propertyId: null });
  localStorage.clear();
});

test("stores and clears the selected property", () => {
  usePropertyStore.getState().setPropertyId("property-1");
  expect(usePropertyStore.getState().propertyId).toBe("property-1");
  expect(localStorage.getItem("hospitality-property")).toContain("property-1");
  usePropertyStore.getState().setPropertyId(null);
  expect(usePropertyStore.getState().propertyId).toBeNull();
});
