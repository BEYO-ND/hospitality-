import { act, fireEvent, render, screen } from "@testing-library/react";
import { Toaster, toast, useToastStore } from "./toast";

beforeEach(() => {
  useToastStore.setState({ toasts: [] });
});

test("error toasts announce assertively and overflow can be expanded", () => {
  render(<Toaster />);
  act(() => toast("Payment failed", "error"));
  expect(screen.getByRole("alert")).toHaveTextContent("Payment failed");
  expect(screen.getByRole("button", { name: "Dismiss" })).toHaveClass("h-8", "w-8");

  act(() => {
    for (let i = 0; i < 4; i += 1) {
      toast(`Notice ${i}`, "info");
    }
  });
  fireEvent.click(screen.getByRole("button", { name: "2 more" }));
  expect(screen.getByText("Notice 0")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Show less" }));
  expect(screen.getByRole("button", { name: "2 more" })).toBeInTheDocument();
});
