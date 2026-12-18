import { fireEvent, render, screen } from "@testing-library/react";
import { Breadcrumbs } from "./breadcrumbs";

test("shows the group and page and links home", () => {
  const onHome = vi.fn();
  render(<Breadcrumbs group="Finance" label="Finance" onHome={onHome} />);
  const nav = screen.getByRole("navigation", { name: /breadcrumb/i });
  expect(nav).toHaveTextContent("Dashboard");
  expect(nav).toHaveTextContent("Finance");
  expect(screen.getByText("Finance", { selector: "[aria-current]" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /dashboard/i }));
  expect(onHome).toHaveBeenCalledTimes(1);
});

test("omits the group when there is none", () => {
  render(<Breadcrumbs label="Permissions" onHome={() => {}} />);
  expect(screen.getByRole("navigation")).toHaveTextContent("Dashboard/Permissions");
});
