import { fireEvent, render, screen } from "@testing-library/react";
import { UuidInput } from "./uuid-input";

test("warns while the value is not a UUID", () => {
  render(<UuidInput aria-label="unit" />);
  const input = screen.getByLabelText("unit");
  fireEvent.change(input, { target: { value: "not-a-uuid" } });
  expect(screen.getByRole("alert")).toHaveTextContent(/not a valid uuid/i);
  expect(input).toHaveAttribute("aria-invalid", "true");

  fireEvent.change(input, { target: { value: "11111111-2222-3333-4444-555555555555" } });
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  expect(input).not.toHaveAttribute("aria-invalid");
});
