import { fireEvent, render, screen } from "@testing-library/react";
import { InlineError } from "./inline-error";

test("shows a readable message and retries", () => {
  const retry = vi.fn();
  render(<InlineError error={new Error("409: Unit is blocked")} onRetry={retry} />);
  expect(screen.getByRole("alert")).toHaveTextContent("409: Unit is blocked");
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(retry).toHaveBeenCalledTimes(1);
});

test("falls back for values that are not errors", () => {
  render(<InlineError error={{ weird: true }} />);
  expect(screen.getByRole("alert")).toHaveTextContent(/something went wrong/i);
});
