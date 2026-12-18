import { fireEvent, render, screen } from "@testing-library/react";
import { ConfirmDialog } from "./confirm-dialog";
import { Modal } from "./modal";

test("renders a modal only when open and closes on Escape", () => {
  const onClose = vi.fn();
  const { rerender } = render(
    <Modal open={false} onClose={onClose} title="Hidden">
      body
    </Modal>,
  );
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

  rerender(
    <Modal open onClose={onClose} title="Visible">
      body
    </Modal>,
  );
  expect(screen.getByRole("dialog")).toHaveTextContent("Visible");
  fireEvent.keyDown(document, { key: "Escape" });
  expect(onClose).toHaveBeenCalledTimes(1);
});

test("confirm dialog calls the handlers", () => {
  const onConfirm = vi.fn();
  const onCancel = vi.fn();
  render(
    <ConfirmDialog open title="Delete?" description="Irreversible" onConfirm={onConfirm} onCancel={onCancel} />,
  );
  expect(screen.getByText("Irreversible")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Confirm" }));
  expect(onConfirm).toHaveBeenCalledTimes(1);
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(onCancel).toHaveBeenCalledTimes(1);
});
