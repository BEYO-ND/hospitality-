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

test("modal header and footer are separated and the close button is touch-sized", () => {
  render(
    <Modal open onClose={() => {}} title="Details" footer={<button type="button">Done</button>}>
      Body
    </Modal>,
  );
  const dialog = screen.getByRole("dialog");
  expect(dialog.querySelector("h2")?.parentElement).toHaveClass("border-b");
  expect(screen.getByText("Done").parentElement).toHaveClass("border-t");
  expect(screen.getByRole("button", { name: /close/i })).toHaveClass("h-11", "w-11");
});

test("confirm dialog calls the handlers", () => {
  const onConfirm = vi.fn();
  const onCancel = vi.fn();
  render(<ConfirmDialog open title="Delete?" description="Irreversible" onConfirm={onConfirm} onCancel={onCancel} />);
  expect(screen.getByText("Irreversible")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Confirm" }));
  expect(onConfirm).toHaveBeenCalledTimes(1);
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(onCancel).toHaveBeenCalledTimes(1);
});

test("danger confirmations highlight the warning and disable actions while busy", () => {
  const { rerender } = render(
    <ConfirmDialog open title="Delete?" description="Irreversible" confirmVariant="danger" onConfirm={() => {}} onCancel={() => {}} />,
  );
  expect(screen.getByText("Irreversible").closest("p")).toHaveClass("text-danger");
  expect(screen.getByRole("button", { name: "Confirm" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Cancel" })).toBeInTheDocument();

  rerender(
    <ConfirmDialog
      open
      title="Delete?"
      description="Irreversible"
      confirmVariant="danger"
      busy
      onConfirm={() => {}}
      onCancel={() => {}}
    />,
  );
  expect(screen.getByRole("button", { name: "Working..." })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Cancel" })).toBeDisabled();
});
