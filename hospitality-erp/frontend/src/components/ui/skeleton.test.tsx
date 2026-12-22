import { render, screen } from "@testing-library/react";
import { DetailSkeleton, TableSkeleton } from "./skeleton";

test("table skeleton announces loading", () => {
  render(<TableSkeleton rows={2} columns={3} />);
  expect(screen.getByRole("status", { name: "Loading" })).toBeInTheDocument();
});

test("detail skeleton announces loading and renders the requested rows", () => {
  const { container } = render(<DetailSkeleton rows={5} />);
  expect(screen.getByRole("status", { name: "Loading" })).toBeInTheDocument();
  // Two header blocks plus two cells per row.
  expect(container.querySelectorAll(".animate-shimmer")).toHaveLength(2 + 5 * 2);
});
