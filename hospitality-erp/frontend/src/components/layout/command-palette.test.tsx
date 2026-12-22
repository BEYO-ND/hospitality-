import { fireEvent, render, screen } from "@testing-library/react";
import { CommandPalette } from "./command-palette";
import type { NavGroup } from "./sidebar";

const groups: NavGroup[] = [
  {
    label: "Front office",
    items: [
      { id: "reservations", label: "Reservations" },
      { id: "folio", label: "Folio" },
    ],
  },
  {
    label: "Finance",
    items: [{ id: "finance", label: "Finance" }],
  },
];

test("opens with Ctrl+K, filters and selects", () => {
  const onSelect = vi.fn();
  render(<CommandPalette groups={groups} onSelect={onSelect} />);

  expect(screen.queryByPlaceholderText(/jump to/i)).not.toBeInTheDocument();
  fireEvent.keyDown(window, { key: "k", ctrlKey: true });
  const input = screen.getByPlaceholderText(/jump to/i);
  expect(screen.getByText("Reservations")).toBeInTheDocument();
  expect(screen.getAllByText("Finance").length).toBeGreaterThan(0);

  fireEvent.change(input, { target: { value: "folio" } });
  expect(screen.queryAllByText("Finance")).toHaveLength(0);
  fireEvent.click(screen.getByRole("button", { name: /folio/i }));
  expect(onSelect).toHaveBeenCalledWith("folio");
  expect(screen.queryByPlaceholderText(/jump to/i)).not.toBeInTheDocument();
});

test("moves through matches with the arrow keys", () => {
  const onSelect = vi.fn();
  render(<CommandPalette groups={groups} onSelect={onSelect} />);
  fireEvent.keyDown(window, { key: "k", ctrlKey: true });
  const input = screen.getByPlaceholderText(/jump to/i);

  fireEvent.keyDown(input, { key: "ArrowUp" });
  fireEvent.keyDown(input, { key: "Enter" });
  expect(onSelect).toHaveBeenLastCalledWith("reservations");

  fireEvent.keyDown(window, { key: "k", ctrlKey: true });
  const reopened = screen.getByPlaceholderText(/jump to/i);
  fireEvent.keyDown(reopened, { key: "ArrowDown" });
  fireEvent.keyDown(reopened, { key: "ArrowDown" });
  fireEvent.keyDown(reopened, { key: "Enter" });
  expect(onSelect).toHaveBeenLastCalledWith("finance");
});

test("shows no matches and selects the first result with Enter", () => {
  const onSelect = vi.fn();
  render(<CommandPalette groups={groups} onSelect={onSelect} />);
  fireEvent.keyDown(window, { key: "k", ctrlKey: true });
  const input = screen.getByPlaceholderText(/jump to/i);

  fireEvent.change(input, { target: { value: "nothing" } });
  expect(screen.getByText(/no matches/i)).toBeInTheDocument();

  fireEvent.change(input, { target: { value: "fin" } });
  fireEvent.keyDown(input, { key: "Enter" });
  expect(onSelect).toHaveBeenCalledWith("finance");
});
