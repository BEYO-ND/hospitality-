import { fireEvent, render, screen } from "@testing-library/react";
import { filterNavGroups, SidebarNav, type NavGroup } from "./sidebar";

const groups: NavGroup[] = [
  {
    label: "Front office",
    items: [
      { id: "reservations", label: "Reservations", permissions: ["pms.reservation.read"] },
      { id: "folio", label: "Folio", permissions: ["guests.folio.read"] },
    ],
  },
  {
    label: "Administration",
    items: [{ id: "permissions", label: "Permissions" }],
  },
];

test("keeps every item when the user has the permissions", () => {
  const visible = filterNavGroups(groups, new Set(["pms.reservation.read", "guests.folio.read"]));
  expect(visible.flatMap((group) => group.items).map((item) => item.id)).toEqual([
    "reservations",
    "folio",
    "permissions",
  ]);
});

test("hides unauthorized items and empty groups", () => {
  const visible = filterNavGroups(groups, new Set(["pms.reservation.read"]));
  expect(visible.map((group) => group.label)).toEqual(["Front office", "Administration"]);
  expect(visible[0].items.map((item) => item.id)).toEqual(["reservations"]);
});

test("drops groups with no visible items", () => {
  const visible = filterNavGroups(groups, new Set());
  expect(visible.map((group) => group.label)).toEqual(["Administration"]);
});

test("prefetches a page on hover and focus", () => {
  const onPrefetch = vi.fn();
  render(
    <SidebarNav
      groups={[{ label: "Front office", items: [{ id: "reservations", label: "Reservations" }] }]}
      active="reservations"
      onSelect={() => {}}
      onPrefetch={onPrefetch}
    />,
  );
  const button = screen.getByRole("button", { name: "Reservations" });
  fireEvent.mouseEnter(button);
  expect(onPrefetch).toHaveBeenCalledWith("reservations");
  onPrefetch.mockClear();
  fireEvent.focus(button);
  expect(onPrefetch).toHaveBeenCalledWith("reservations");
});

test("reorders pinned items by drag and Alt+arrows", () => {
  const onReorderPinned = vi.fn();
  const onMovePinned = vi.fn();
  render(
    <SidebarNav
      groups={[
        {
          label: "Pinned",
          reorderable: true,
          items: [
            { id: "a", label: "Alpha" },
            { id: "b", label: "Beta" },
          ],
        },
      ]}
      active=""
      onSelect={() => {}}
      onReorderPinned={onReorderPinned}
      onMovePinned={onMovePinned}
    />,
  );
  const dataTransfer = { setData: vi.fn(), getData: () => "a", effectAllowed: "", dropEffect: "" };
  fireEvent.dragStart(screen.getByRole("button", { name: "Alpha" }).closest("li")!, { dataTransfer });
  fireEvent.drop(screen.getByRole("button", { name: "Beta" }).closest("li")!, { dataTransfer });
  expect(onReorderPinned).toHaveBeenCalledWith("a", "b");

  fireEvent.keyDown(screen.getByRole("button", { name: "Beta" }), { key: "ArrowUp", altKey: true });
  expect(onMovePinned).toHaveBeenCalledWith("b", -1);
});
