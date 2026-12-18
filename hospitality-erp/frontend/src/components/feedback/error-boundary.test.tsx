import { render, screen } from "@testing-library/react";
import { ErrorBoundary } from "./error-boundary";

function Broken(): React.ReactElement {
  throw new Error("boom");
}

test("renders the fallback when a child throws", () => {
  const spy = vi.spyOn(console, "error").mockImplementation(() => {});
  try {
    render(
      <ErrorBoundary>
        <Broken />
      </ErrorBoundary>,
    );
    expect(screen.getByRole("alert")).toHaveTextContent(/unexpected error/i);
    expect(screen.getByRole("button", { name: /reload/i })).toBeInTheDocument();
  } finally {
    spy.mockRestore();
  }
});

test("renders children when nothing throws", () => {
  render(
    <ErrorBoundary>
      <p>healthy content</p>
    </ErrorBoundary>,
  );
  expect(screen.getByText("healthy content")).toBeInTheDocument();
});
