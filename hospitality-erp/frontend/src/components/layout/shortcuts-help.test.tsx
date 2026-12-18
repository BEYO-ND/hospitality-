import { fireEvent, render, screen } from "@testing-library/react";
import { ShortcutsHelp } from "./shortcuts-help";

test("opens the shortcuts overlay on ?", () => {
  render(<ShortcutsHelp />);
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  fireEvent.keyDown(window, { key: "?" });
  expect(screen.getByRole("dialog")).toHaveTextContent("Keyboard shortcuts");
  expect(screen.getByText("Ctrl / Cmd + K")).toBeInTheDocument();
});

test("does not open while typing in an input", () => {
  render(
    <div>
      <input aria-label="comment" />
      <ShortcutsHelp />
    </div>,
  );
  const input = screen.getByLabelText("comment");
  input.focus();
  fireEvent.keyDown(input, { key: "?" });
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
});
