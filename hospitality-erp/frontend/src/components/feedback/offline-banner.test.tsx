import { act, render, screen } from "@testing-library/react";
import { OfflineBanner } from "./offline-banner";

test("shows and hides with connectivity events", () => {
  render(<OfflineBanner />);
  expect(screen.queryByRole("status")).not.toBeInTheDocument();

  act(() => {
    window.dispatchEvent(new Event("offline"));
  });
  expect(screen.getByRole("status")).toHaveTextContent(/offline/i);

  act(() => {
    window.dispatchEvent(new Event("online"));
  });
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
});
