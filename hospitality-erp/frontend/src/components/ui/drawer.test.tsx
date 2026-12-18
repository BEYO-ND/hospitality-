import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { Drawer } from "./drawer";

function Harness() {
  const [open, setOpen] = useState(true);
  return (
    <Drawer open={open} onClose={() => setOpen(false)} title="Reservation">
      <p>RSV-1</p>
    </Drawer>
  );
}

test("renders the drawer content and closes on Escape", () => {
  render(<Harness />);
  const dialog = screen.getByRole("dialog");
  expect(dialog).toHaveTextContent("Reservation");
  expect(dialog).toHaveTextContent("RSV-1");
  fireEvent.keyDown(document, { key: "Escape" });
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
});

test("closes from the backdrop and the close button", () => {
  const onClose = vi.fn();
  const { rerender } = render(
    <Drawer open onClose={onClose} title="Panel">
      body
    </Drawer>,
  );
  fireEvent.click(screen.getByRole("button", { name: /dismiss panel/i }));
  expect(onClose).toHaveBeenCalledTimes(1);
  fireEvent.click(screen.getByRole("button", { name: /close panel/i }));
  expect(onClose).toHaveBeenCalledTimes(2);
  rerender(
    <Drawer open onClose={onClose} title="Panel">
      body
    </Drawer>,
  );
  expect(screen.getByRole("dialog")).toBeInTheDocument();
});
