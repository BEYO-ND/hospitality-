import { fireEvent, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { StatCard } from "./stat-card";

test("renders KPI change, hint, sparkline and click action", () => {
  const onClick = vi.fn();
  const { container } = render(
    <StatCard
      label="Occupancy"
      value="82%"
      hint="82 of 100 rooms"
      change={{ value: 4.5, period: "vs last week" }}
      trend={[70, 74, 72, 80, 78, 81, 82]}
      onClick={onClick}
    />,
  );
  expect(screen.getByRole("button", { name: /occupancy/i })).toHaveClass("rounded-card");
  expect(screen.getByText("+4.5%")).toHaveClass("text-xs");
  expect(screen.getByText("vs last week")).toHaveClass("text-xs");
  expect(container.querySelector("svg polyline")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /occupancy/i }));
  expect(onClick).toHaveBeenCalledTimes(1);
});
