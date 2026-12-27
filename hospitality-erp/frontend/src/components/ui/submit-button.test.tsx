import { fireEvent, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { SubmitButton } from "./submit-button";

test("pending submit blocks clicks and announces progress", () => {
  const onClick = vi.fn();
  const { rerender } = render(
    <SubmitButton pending onClick={onClick}>
      Save
    </SubmitButton>,
  );
  const button = screen.getByRole("button", { name: /save/i });
  expect(button).toBeDisabled();
  expect(button).toHaveAttribute("aria-busy", "true");
  expect(screen.getByRole("status")).toHaveTextContent("Saving");
  fireEvent.click(button);
  expect(onClick).not.toHaveBeenCalled();

  rerender(
    <SubmitButton success onClick={onClick}>
      Save
    </SubmitButton>,
  );
  expect(screen.getByRole("button", { name: /save/i })).toBeDisabled();
  expect(screen.getByRole("status")).toHaveTextContent("Saved");
});
