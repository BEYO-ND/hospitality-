import { render, screen } from "@testing-library/react";
import { CountUp } from "./count-up";

test("animates up to the target value", async () => {
  render(<CountUp value={50} format={(value) => `${Math.round(value)}%`} />);
  // Generous timeout: the animation runs in real time and CI can be slow.
  expect(await screen.findByText("50%", {}, { timeout: 3000 })).toBeInTheDocument();
});

test("skips the animation when reduced motion is requested", () => {
  const original = window.matchMedia;
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches: true,
    media: query,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  })) as unknown as typeof window.matchMedia;
  try {
    render(<CountUp value={42} />);
    expect(screen.getByText("42")).toBeInTheDocument();
  } finally {
    window.matchMedia = original;
  }
});
