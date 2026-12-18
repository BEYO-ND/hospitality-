import { fireEvent, render, screen } from "@testing-library/react";
import { Login } from "./Login";

test("renders the login fields", () => {
  render(<Login onLogin={() => {}} />);
  expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
  expect(screen.getByLabelText(/password/i, { selector: "input" })).toBeInTheDocument();
  expect(screen.getByLabelText(/tenant code/i)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /sign in/i })).toBeInTheDocument();
});

test("prefills the last tenant code", () => {
  localStorage.setItem("hospitality-last-tenant", "demo");
  render(<Login onLogin={() => {}} />);
  expect(screen.getByLabelText(/tenant code/i)).toHaveValue("demo");
  localStorage.clear();
});

test("toggles password visibility", () => {
  render(<Login onLogin={() => {}} />);
  const password = screen.getByLabelText(/password/i, { selector: "input" });
  expect(password).toHaveAttribute("type", "password");
  fireEvent.click(screen.getByRole("button", { name: /show password/i }));
  expect(password).toHaveAttribute("type", "text");
});
