import { fireEvent, render, screen } from "@testing-library/react";
import { Drawer } from "./drawer";

test("renders a dialog with its title and closes on Escape", () => {
  const onClose = vi.fn();
  render(
    <Drawer open onClose={onClose} title="Reservation">
      body
    </Drawer>,
  );
  expect(screen.getByRole("dialog")).toHaveTextContent("Reservation");
  expect(screen.getByRole("heading", { name: "Reservation" }).parentElement).toHaveClass("border-b");
  expect(screen.getByRole("button", { name: /close/i })).toHaveClass("h-11", "w-11");
  fireEvent.keyDown(document, { key: "Escape" });
  expect(onClose).toHaveBeenCalledTimes(1);
});

test("traps tab inside the panel", () => {
  render(
    <Drawer open onClose={() => {}} title="Panel" footer={<button type="button">Last</button>}>
      <button type="button">First</button>
    </Drawer>,
  );
  const dialog = screen.getByRole("dialog");
  const focusable = Array.from(dialog.querySelectorAll<HTMLElement>("button"));
  const first = focusable[0];
  const last = focusable[focusable.length - 1];

  last.focus();
  fireEvent.keyDown(document, { key: "Tab" });
  expect(document.activeElement).toBe(first);

  first.focus();
  fireEvent.keyDown(document, { key: "Tab", shiftKey: true });
  expect(document.activeElement).toBe(last);
});

test("restores focus to the trigger when closed", () => {
  const trigger = document.createElement("button");
  document.body.appendChild(trigger);
  trigger.focus();

  const { rerender } = render(
    <Drawer open onClose={() => {}} title="Panel">
      body
    </Drawer>,
  );
  expect(document.activeElement).not.toBe(trigger);

  rerender(
    <Drawer open={false} onClose={() => {}} title="Panel">
      body
    </Drawer>,
  );
  expect(document.activeElement).toBe(trigger);
  trigger.remove();
});
