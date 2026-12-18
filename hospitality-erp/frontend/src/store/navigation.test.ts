import { useNavigationStore } from "./navigation";

afterEach(() => {
  useNavigationStore.setState({ recent: [], pinned: [] });
  localStorage.clear();
});

test("recent visits are deduplicated and capped", () => {
  const { visit } = useNavigationStore.getState();
  ["a", "b", "c", "d", "e", "f", "a"].forEach(visit);
  expect(useNavigationStore.getState().recent).toEqual(["a", "f", "e", "d", "c"]);
});

test("pins can be toggled and persist", () => {
  const { togglePin } = useNavigationStore.getState();
  togglePin("finance");
  expect(useNavigationStore.getState().pinned).toEqual(["finance"]);
  expect(localStorage.getItem("hospitality-navigation")).toContain("finance");
  togglePin("finance");
  expect(useNavigationStore.getState().pinned).toEqual([]);
});
