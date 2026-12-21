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

test("pinned items can be reordered and moved", () => {
  useNavigationStore.setState({ pinned: ["a", "b", "c"] });
  const { reorderPinned, movePinned } = useNavigationStore.getState();
  reorderPinned("c", "a");
  expect(useNavigationStore.getState().pinned).toEqual(["c", "a", "b"]);
  reorderPinned("c", "missing");
  expect(useNavigationStore.getState().pinned).toEqual(["c", "a", "b"]);
  movePinned("c", 1);
  expect(useNavigationStore.getState().pinned).toEqual(["a", "c", "b"]);
  movePinned("c", 1);
  expect(useNavigationStore.getState().pinned).toEqual(["a", "b", "c"]);
  movePinned("c", 1); // already last: no-op
  expect(useNavigationStore.getState().pinned).toEqual(["a", "b", "c"]);
});
