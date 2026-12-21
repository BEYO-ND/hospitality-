import { fireEvent, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { usePullToRefresh } from "./use-pull-to-refresh";

function Harness({ onRefresh }: { onRefresh: () => void }) {
  const pull = usePullToRefresh(onRefresh);
  return <span data-testid="pull">{pull}</span>;
}

test("triggers refresh when released past the threshold", () => {
  const onRefresh = vi.fn();
  render(<Harness onRefresh={onRefresh} />);
  fireEvent.touchStart(document, { touches: [{ clientY: 0 }] });
  fireEvent.touchMove(document, { touches: [{ clientY: 200 }] });
  expect(Number(screen.getByTestId("pull").textContent)).toBeGreaterThan(0);
  fireEvent.touchEnd(document);
  expect(onRefresh).toHaveBeenCalledTimes(1);
  expect(screen.getByTestId("pull")).toHaveTextContent("0");
});

test("does not refresh on a short pull", () => {
  const onRefresh = vi.fn();
  render(<Harness onRefresh={onRefresh} />);
  fireEvent.touchStart(document, { touches: [{ clientY: 0 }] });
  fireEvent.touchMove(document, { touches: [{ clientY: 40 }] });
  fireEvent.touchEnd(document);
  expect(onRefresh).not.toHaveBeenCalled();
});
