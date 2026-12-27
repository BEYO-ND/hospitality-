import { fireEvent, render, screen } from "@testing-library/react";
import { useRef } from "react";
import { useFocusTrap } from "./use-focus-trap";

function Harness({ open, onClose }: { open: boolean; onClose: () => void }) {
  const panel = useRef<HTMLDivElement>(null);
  useFocusTrap(open, panel, onClose);
  return (
    <>
      <button type="button">Trigger</button>
      {open && (
        <div ref={panel} role="dialog" tabIndex={-1}>
          <button type="button" disabled>
            Disabled
          </button>
          <button type="button">First</button>
          <button type="button">Last</button>
        </div>
      )}
    </>
  );
}

test("focus trap skips disabled controls, pulls focus back inside, and restores it on close", () => {
  const onClose = vi.fn();
  const trigger = document.createElement("button");
  document.body.appendChild(trigger);
  trigger.focus();

  const { rerender } = render(<Harness open onClose={onClose} />);
  const last = screen.getByRole("button", { name: "Last" });
  last.focus();
  fireEvent.keyDown(document, { key: "Tab" });
  expect(screen.getByRole("button", { name: "First" })).toHaveFocus();

  trigger.focus();
  fireEvent.keyDown(document, { key: "Tab" });
  expect(screen.getByRole("button", { name: "First" })).toHaveFocus();

  fireEvent.keyDown(document, { key: "Escape" });
  expect(onClose).toHaveBeenCalledTimes(1);

  rerender(<Harness open={false} onClose={onClose} />);
  expect(trigger).toHaveFocus();
  trigger.remove();
});
