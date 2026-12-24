import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { switchTenant } from "../../api";
import { useSessionStore } from "../../store/session";
import { AccountMenu } from "./account-menu";

vi.mock("../../api", () => ({
  listMyTenants: vi.fn().mockResolvedValue([
    {
      tenant_id: "11111111-2222-3333-4444-555555555555",
      tenant_code: "first",
      tenant_name: "First Hotel",
      membership_id: "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
    },
    {
      tenant_id: "99999999-2222-3333-4444-555555555555",
      tenant_code: "second",
      tenant_name: "Second Hotel",
      membership_id: "bbbbbbbb-bbbb-cccc-dddd-eeeeeeeeeeee",
    },
  ]),
  switchTenant: vi.fn().mockResolvedValue({
    access_token: "next-access",
    refresh_token: "next-refresh",
    token_type: "bearer",
    expires_in: 900,
    tenant_id: "99999999-2222-3333-4444-555555555555",
    membership_id: "bbbbbbbb-bbbb-cccc-dddd-eeeeeeeeeeee",
  }),
}));

const tenantId = "11111111-2222-3333-4444-555555555555";

function renderMenu(onLogout: () => void = () => {}) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <AccountMenu tenantId={tenantId} token="t" onLogout={onLogout} />
    </QueryClientProvider>,
  );
}

test("opens the account menu and signs out after confirmation", async () => {
  const onLogout = vi.fn();
  renderMenu(onLogout);

  expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /account menu/i }));
  const menu = screen.getByRole("menu");
  await waitFor(() => expect(menu).toHaveTextContent("First Hotel · first"));
  expect(menu).not.toHaveTextContent(tenantId);
  expect(menu).not.toHaveTextContent("aaaaaaaa");
  expect(menu).toHaveTextContent(/appearance/i);

  fireEvent.click(screen.getByRole("button", { name: /sign out/i }));
  const dialog = screen.getByRole("dialog");
  expect(onLogout).not.toHaveBeenCalled();
  fireEvent.click(within(dialog).getByRole("button", { name: /sign out/i }));
  expect(onLogout).toHaveBeenCalledTimes(1);
});

test("closes on Escape", () => {
  renderMenu();
  fireEvent.click(screen.getByRole("button", { name: /account menu/i }));
  expect(screen.getByRole("menu")).toBeInTheDocument();
  fireEvent.keyDown(document, { key: "Escape" });
  expect(screen.queryByRole("menu")).not.toBeInTheDocument();
});

test("opens the About section with creator details", () => {
  renderMenu();
  fireEvent.click(screen.getByRole("button", { name: /account menu/i }));
  fireEvent.click(screen.getByRole("menuitem", { name: /^about$/i }));

  const dialog = screen.getByRole("dialog", { name: "About Hospitality Plus" });
  expect(dialog).toHaveTextContent("BEYOND Software Creation");
  expect(dialog).toHaveTextContent("T.D Rasindu Dulshan Siriwardhana");
  expect(dialog).toHaveTextContent("BSc Engineering (Computer Engineering)");
  expect(within(dialog).getByRole("link", { name: /dulshansiriwardhanaofficial@gmail.com/i })).toHaveAttribute(
    "href",
    "mailto:dulshansiriwardhanaofficial@gmail.com",
  );
  expect(within(dialog).getByRole("link", { name: /\+94 76 398 7108/i })).toHaveAttribute("href", "tel:+94763987108");
});

test("switches to another tenant", async () => {
  useSessionStore.setState({ session: null });
  renderMenu();
  fireEvent.click(screen.getByRole("button", { name: /account menu/i }));
  fireEvent.click(await screen.findByRole("menuitem", { name: /second hotel/i }));

  await waitFor(() =>
    expect(vi.mocked(switchTenant)).toHaveBeenCalledWith("t", "99999999-2222-3333-4444-555555555555"),
  );
  await waitFor(() =>
    expect(useSessionStore.getState().session?.tenant_id).toBe("99999999-2222-3333-4444-555555555555"),
  );
});
