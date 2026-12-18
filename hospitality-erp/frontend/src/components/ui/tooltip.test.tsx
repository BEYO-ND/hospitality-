import { render, screen } from "@testing-library/react";
import { Tooltip } from "./tooltip";

test("renders the tooltip label with a button trigger", () => {
  render(
    <Tooltip label="Toggle theme">
      <button type="button">Theme</button>
    </Tooltip>,
  );
  expect(screen.getByRole("tooltip")).toHaveTextContent("Toggle theme");
  expect(screen.getByRole("button", { name: "Theme" })).toBeInTheDocument();
});
