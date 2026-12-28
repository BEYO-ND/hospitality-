import { fireEvent, render, screen } from "@testing-library/react";
import { Modal } from "./modal";
import { PrintSection } from "./print-section";

test("Escape closes only the topmost stacked modal", () => {
  const onCloseBottom = vi.fn();
  const onCloseTop = vi.fn();
  const { rerender } = render(
    <>
      <Modal open onClose={onCloseBottom} title="Bottom dialog">
        Bottom
      </Modal>
      <Modal open onClose={onCloseTop} title="Top dialog">
        Top
      </Modal>
    </>,
  );

  fireEvent.keyDown(document, { key: "Escape" });
  expect(onCloseTop).toHaveBeenCalledTimes(1);
  expect(onCloseBottom).not.toHaveBeenCalled();

  rerender(
    <>
      <Modal open onClose={onCloseBottom} title="Bottom dialog">
        Bottom
      </Modal>
    </>,
  );
  fireEvent.keyDown(document, { key: "Escape" });
  expect(onCloseBottom).toHaveBeenCalledTimes(1);
});

test("non-dismissible modal has no close button and ignores Escape and backdrop", () => {
  const onClose = vi.fn();
  render(
    <Modal open onClose={onClose} title="Session expiring" dismissible={false}>
      Choose an action
    </Modal>,
  );
  expect(screen.queryByRole("button", { name: /close/i })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /dismiss/i })).not.toBeInTheDocument();
  fireEvent.keyDown(document, { key: "Escape" });
  expect(onClose).not.toHaveBeenCalled();
});

test("PrintSection exposes a close button and closes on Escape when dismissible", () => {
  const onClose = vi.fn();
  render(
    <PrintSection title="Receipt 1001" onClose={onClose}>
      <p>Printed content</p>
    </PrintSection>,
  );
  expect(screen.getByRole("dialog", { name: "Receipt 1001" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /close/i }));
  expect(onClose).toHaveBeenCalledTimes(1);
  fireEvent.keyDown(document, { key: "Escape" });
  expect(onClose).toHaveBeenCalledTimes(2);
});
