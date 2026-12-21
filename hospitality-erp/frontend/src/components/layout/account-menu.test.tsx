import { fireEvent, render, screen, within } from "@testing-library/react";
import { AccountMenu } from "./account-menu";

const tenantId = "11111111-2222-3333-4444-555555555555";
const membershipId = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee";

test("opens the account menu and signs out after confirmation", () => {
  const onLogout = vi.fn();
  render(<AccountMenu tenantId={tenantId} membershipId={membershipId} onLogout={onLogout} />);

  expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /account menu/i }));
  const menu = screen.getByRole("menu");
  expect(menu).toHaveTextContent(tenantId);
  expect(menu).toHaveTextContent(membershipId);
  expect(menu).toHaveTextContent(/appearance/i);

  fireEvent.click(screen.getByRole("button", { name: /sign out/i }));
  const dialog = screen.getByRole("dialog");
  expect(onLogout).not.toHaveBeenCalled();
  fireEvent.click(within(dialog).getByRole("button", { name: /sign out/i }));
  expect(onLogout).toHaveBeenCalledTimes(1);
});

test("closes on Escape", () => {
  render(<AccountMenu tenantId={tenantId} membershipId={membershipId} onLogout={() => {}} />);
  fireEvent.click(screen.getByRole("button", { name: /account menu/i }));
  expect(screen.getByRole("menu")).toBeInTheDocument();
  fireEvent.keyDown(document, { key: "Escape" });
  expect(screen.queryByRole("menu")).not.toBeInTheDocument();
});
