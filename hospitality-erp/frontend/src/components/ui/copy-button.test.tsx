import { act, fireEvent, render, screen } from "@testing-library/react";
import { CopyButton } from "./copy-button";

test("copies the value and confirms", async () => {
  vi.useFakeTimers();
  const writeText = vi.fn().mockResolvedValue(undefined);
  Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
  try {
    render(<CopyButton value="tenant-123" label="tenant id" />);
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: /copy tenant id/i }));
    });
    expect(writeText).toHaveBeenCalledWith("tenant-123");
    expect(screen.getByRole("button", { name: /copied/i })).toBeInTheDocument();
    act(() => vi.advanceTimersByTime(1500));
    expect(screen.getByRole("button", { name: /copy tenant id/i })).toBeInTheDocument();
  } finally {
    vi.useRealTimers();
  }
});
