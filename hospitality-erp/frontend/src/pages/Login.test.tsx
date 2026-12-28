import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { acceptInvitation, login } from "../api";
import { Login } from "./Login";

vi.mock("../api", () => ({
  ApiError: class ApiError extends Error {
    constructor(
      public status: number,
      public detail: string,
    ) {
      super(`${status}: ${detail}`);
    }
  },
  login: vi.fn(),
  acceptInvitation: vi.fn().mockResolvedValue({ tenant_id: "t", membership_id: "m", email: "invitee@example.com" }),
}));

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

test("accepts an invitation and returns to sign in", async () => {
  render(<Login onLogin={() => {}} />);
  fireEvent.click(screen.getByRole("button", { name: /have an invitation/i }));
  fireEvent.change(screen.getByLabelText(/email/i), { target: { value: "invitee@example.com" } });
  fireEvent.change(screen.getByLabelText(/password/i, { selector: "input" }), {
    target: { value: "secret-password" },
  });
  fireEvent.change(screen.getByLabelText(/tenant code/i), { target: { value: "demo" } });
  fireEvent.change(screen.getByLabelText(/invitation token/i), { target: { value: "inv-token" } });
  fireEvent.click(screen.getByRole("button", { name: /accept invitation/i }));

  await waitFor(() =>
    expect(vi.mocked(acceptInvitation)).toHaveBeenCalledWith({
      email: "invitee@example.com",
      password: "secret-password",
      tenant_code: "demo",
      token: "inv-token",
    }),
  );
  await waitFor(() => expect(screen.getByRole("button", { name: /sign in/i })).toBeInTheDocument());
});

test("summarizes and focuses a missing invitation token in invite mode", () => {
  render(<Login onLogin={() => {}} />);
  fireEvent.click(screen.getByRole("button", { name: /have an invitation/i }));
  fireEvent.change(screen.getByLabelText(/email/i), { target: { value: "invitee@example.com" } });
  fireEvent.change(screen.getByLabelText(/password/i, { selector: "input" }), {
    target: { value: "secret-password" },
  });
  fireEvent.change(screen.getByLabelText(/tenant code/i), { target: { value: "demo" } });
  fireEvent.click(screen.getByRole("button", { name: /accept invitation/i }));

  const summary = screen.getByText(/1 field needs attention/i).closest('[role="alert"]')!;
  expect(summary).toHaveTextContent(/Invitation token: Enter the invitation token\./i);
  const token = screen.getByLabelText(/invitation token/i);
  expect(token).toHaveFocus();

  fireEvent.change(token, { target: { value: "abc" } });
  fireEvent.click(screen.getByRole("button", { name: /accept invitation/i }));
  expect(vi.mocked(acceptInvitation)).toHaveBeenCalledWith({
    email: "invitee@example.com",
    password: "secret-password",
    tenant_code: "demo",
    token: "abc",
  });
});

test("password eye toggle stays a button without submitting or losing the label", () => {
  render(<Login onLogin={() => {}} />);
  const password = screen.getByLabelText(/password/i, { selector: "input" });
  fireEvent.click(screen.getByRole("button", { name: /show password/i }));

  expect(password).toHaveAttribute("type", "text");
  expect(vi.mocked(login)).not.toHaveBeenCalled();
  expect(screen.queryByText(/3 fields need attention/i)).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: /hide password/i })).toHaveClass("h-10", "w-10");
});

test("places the server error alert inside the form directly above submit", async () => {
  vi.mocked(login).mockRejectedValueOnce(new Error("server unavailable"));
  render(<Login onLogin={() => {}} />);
  fireEvent.change(screen.getByLabelText(/email/i), { target: { value: "me@example.com" } });
  fireEvent.change(screen.getByLabelText(/password/i, { selector: "input" }), {
    target: { value: "secret" },
  });
  fireEvent.change(screen.getByLabelText(/tenant code/i), { target: { value: "demo" } });
  fireEvent.click(screen.getByRole("button", { name: /^sign in$/i }));

  const form = document.querySelector("form")!;
  const alert = await within(form).findByRole("alert");
  expect(alert).toHaveTextContent("server unavailable");
  const submitButton = within(form).getByRole("button", { name: /^sign in$/i });
  expect(alert.compareDocumentPosition(submitButton) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
});
