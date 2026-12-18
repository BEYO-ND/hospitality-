import { render } from "@testing-library/react";
import { EmptyState } from "../feedback/empty-state";
import { ErrorState } from "../feedback/error-state";
import { Badge, StatusBadge } from "./badge";

test("status badge markup is stable", () => {
  const { container } = render(
    <div>
      {["tentative", "confirmed", "checked_in", "checked_out", "cancelled", "no_show", "posted"].map((status) => (
        <StatusBadge key={status} status={status} />
      ))}
    </div>,
  );
  expect(container).toMatchSnapshot();
});

test("badge variants markup is stable", () => {
  const { container } = render(
    <div>
      {(["default", "success", "warning", "danger", "info", "muted"] as const).map((variant) => (
        <Badge key={variant} variant={variant}>
          {variant}
        </Badge>
      ))}
    </div>,
  );
  expect(container).toMatchSnapshot();
});

test("feedback states markup is stable", () => {
  const { container } = render(
    <div>
      <EmptyState title="No reservations yet" description="Create the first one." />
      <ErrorState message="409: Unit is blocked" onRetry={() => {}} />
    </div>,
  );
  expect(container).toMatchSnapshot();
});
