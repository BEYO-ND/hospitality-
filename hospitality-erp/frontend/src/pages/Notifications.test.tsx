import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { deliverNotification, sendNotification } from "../api";
import { Notifications } from "./Notifications";

vi.mock("../api", () => ({
  listNotificationTemplates: vi
    .fn()
    .mockResolvedValue([{ id: "tpl-1", code: "welcome", name: "Welcome email", channel: "email", is_active: true }]),
  listNotifications: vi.fn().mockResolvedValue([
    {
      id: "n-1",
      template_id: "tpl-1",
      recipient_code: "guest@example.com",
      status: "queued",
      created_at: "2026-12-20T10:00:00Z",
      read_at: null,
    },
  ]),
  createNotificationTemplate: vi.fn().mockResolvedValue({ id: "tpl-2", code: "late" }),
  sendNotification: vi.fn().mockResolvedValue({ notification_id: "n-1", delivery_id: "d-1", channel: "email" }),
  deliverNotification: vi.fn().mockResolvedValue({ id: "d-1", status: "sent", attempts: 1 }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("lists templates and the inbox, sends a notification and delivers it", async () => {
  renderWithQuery(<Notifications token="t" />);
  expect(await screen.findByText("welcome")).toBeInTheDocument();
  expect(await screen.findByText("guest@example.com")).toBeInTheDocument();

  fireEvent.change(screen.getByRole("combobox", { name: "Template" }), { target: { value: "tpl-1" } });
  fireEvent.change(screen.getByPlaceholderText("Recipient code"), { target: { value: "guest@example.com" } });
  fireEvent.click(screen.getByRole("button", { name: /send/i }));
  await waitFor(() =>
    expect(vi.mocked(sendNotification)).toHaveBeenCalledWith("t", {
      template_id: "tpl-1",
      recipient_code: "guest@example.com",
    }),
  );

  fireEvent.click(await screen.findByRole("button", { name: /deliver/i }));
  await waitFor(() => expect(vi.mocked(deliverNotification)).toHaveBeenCalledWith("t", "n-1"));
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Notifications token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
