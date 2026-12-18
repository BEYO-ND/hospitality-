import { render } from "@testing-library/react";
import axe from "axe-core";
import { Login } from "./Login";

test("login page has no detectable accessibility violations", async () => {
  const { container } = render(<Login onLogin={() => {}} />);
  const results = await axe.run(container);
  expect(results.violations).toEqual([]);
});
