import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { vi } from "vitest";
import { DateRangeField } from "./date-range-field";
import { Field } from "./field";
import { FormErrorSummary } from "./form-error-summary";
import { Input } from "./input";
import { MoneyInput } from "./money-input";

test("money input groups when idle and normalizes on blur", () => {
  function Harness() {
    const [value, setValue] = useState("1200.5");
    return <MoneyInput aria-label="Amount" value={value} onChange={setValue} />;
  }
  render(<Harness />);
  const input = screen.getByLabelText("Amount");
  expect(input).toHaveValue("1,200.50");
  fireEvent.focus(input);
  expect(input).toHaveValue("1200.5");
  fireEvent.change(input, { target: { value: "99.9abc" } });
  fireEvent.blur(input);
  expect(input).toHaveValue("99.90");
});

test("date range presets apply immediately", () => {
  const onSubmit = vi.fn();
  render(<DateRangeField value={{ start: "2026-01-01", end: "2026-01-31" }} onChange={() => {}} onSubmit={onSubmit} />);
  fireEvent.click(screen.getByRole("button", { name: "Last 7 days" }));
  expect(onSubmit).toHaveBeenCalledWith({ start: expect.any(String), end: expect.any(String) });
});

test("date range apply is disabled while pending", () => {
  render(
    <DateRangeField
      value={{ start: "2026-01-01", end: "2026-01-31" }}
      onChange={() => {}}
      onSubmit={() => {}}
      pending
    />,
  );
  expect(screen.getByRole("button", { name: "Apply" })).toBeDisabled();
});

test("error summary jumps to the invalid field", () => {
  const onJump = vi.fn();
  render(<FormErrorSummary errors={{ email: { message: "Required" } }} labels={{ email: "Email" }} onJump={onJump} />);
  fireEvent.click(screen.getByRole("button", { name: /email: required/i }));
  expect(onJump).toHaveBeenCalledWith("email");
});

test("field errors highlight the associated control and announce the message", () => {
  render(
    <Field label="Email" error="Enter a valid email">
      <Input aria-label="Email" />
    </Field>,
  );
  expect(screen.getByRole("alert")).toHaveTextContent("Enter a valid email");
  expect(screen.getByLabelText("Email").closest("label")?.className).toContain("border-danger/70");
});

test("aria-invalid controls receive danger styling", () => {
  render(<Input aria-label="Email" aria-invalid />);
  expect(screen.getByLabelText("Email").className).toContain("aria-[invalid=true]:border-danger/70");
});
