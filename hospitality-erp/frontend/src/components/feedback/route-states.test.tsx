import { fireEvent, render, screen } from "@testing-library/react";
import { NotFound } from "./not-found";
import { PermissionDenied } from "./permission-denied";

test("not found page offers a way home", () => {
  const onHome = vi.fn();
  render(<NotFound onHome={onHome} />);
  expect(screen.getByText("404")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /dashboard/i }));
  expect(onHome).toHaveBeenCalledTimes(1);
});

test("permission denied page explains the situation", () => {
  const onHome = vi.fn();
  render(<PermissionDenied onHome={onHome} />);
  expect(screen.getByText("403")).toBeInTheDocument();
  expect(screen.getByText(/do not have access/i)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /dashboard/i }));
  expect(onHome).toHaveBeenCalledTimes(1);
});
