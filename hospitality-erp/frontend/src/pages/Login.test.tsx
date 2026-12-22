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

test("validates inline, summarizes and focuses the first invalid field", () => {
  render(<Login onLogin={() => {}} />);
  fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

  expect(screen.getByText(/3 fields need attention/i)).toBeInTheDocument();
  expect(screen.getAllByText(/enter your email address/i).length).toBeGreaterThan(0);
  expect(screen.getAllByText(/enter your password/i).length).toBeGreaterThan(0);
  expect(screen.getAllByText(/enter the tenant code/i).length).toBeGreaterThan(0);
  expect(document.activeElement).toBe(screen.getByLabelText(/email/i));
});

test("rejects a malformed email and clears the message when edited", () => {
  render(<Login onLogin={() => {}} />);
  const email = screen.getByLabelText(/email/i);
  fireEvent.change(email, { target: { value: "not-an-email" } });
  fireEvent.change(screen.getByLabelText(/password/i, { selector: "input" }), { target: { value: "x" } });
  fireEvent.change(screen.getByLabelText(/tenant code/i), { target: { value: "demo" } });
  fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

  expect(screen.getAllByText(/does not look like an email/i).length).toBeGreaterThan(0);
  fireEvent.change(email, { target: { value: "me@example.com" } });
  expect(screen.queryAllByText(/does not look like an email/i)).toHaveLength(0);
});
