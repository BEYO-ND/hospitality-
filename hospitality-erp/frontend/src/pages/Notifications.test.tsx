import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expectNoA11yViolations } from "../test/axe";
import { vi } from "vitest";
import { deliverNotification, markNotificationRead, retryOutboxEvent, sendNotification, undoOutboxRetry } from "../api";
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
  listOutboxEvents: vi.fn().mockResolvedValue([
    {
      event_id: "e-1",
      event_type: "reservation.confirmed",
      status: "failed",
      attempts: 3,
      occurred_at: "2026-12-20T10:00:00Z",
      dead_letter_reason: "endpoint down",
    },
  ]),
  retryOutboxEvent: vi.fn().mockResolvedValue({ event_id: "e-1", status: "pending" }),
  undoOutboxRetry: vi.fn().mockResolvedValue({ event_id: "e-1", status: "failed" }),
  createNotificationTemplate: vi.fn().mockResolvedValue({ id: "tpl-2", code: "late" }),
  sendNotification: vi.fn().mockResolvedValue({ notification_id: "n-1", delivery_id: "d-1", channel: "email" }),
  deliverNotification: vi.fn().mockResolvedValue({ id: "d-1", status: "sent", attempts: 1 }),
  markNotificationRead: vi.fn().mockResolvedValue({ id: "n-1", read_at: "2026-12-20T11:00:00Z" }),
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

test("retries a failed outbox event and can undo the retry", async () => {
  renderWithQuery(<Notifications token="t" />);
  expect(await screen.findByText("reservation.confirmed")).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: /^retry$/i }));
  await waitFor(() => expect(vi.mocked(retryOutboxEvent)).toHaveBeenCalledWith("t", "e-1"));

  fireEvent.click(await screen.findByRole("button", { name: /undo retry/i }));
  await waitFor(() => expect(vi.mocked(undoOutboxRetry)).toHaveBeenCalledWith("t", "e-1"));
});

test("bulk marks selected inbox rows read", async () => {
  renderWithQuery(<Notifications token="t" />);
  await screen.findByText("guest@example.com");

  fireEvent.click(screen.getByRole("checkbox", { name: "Select row n-1" }));
  expect(screen.getByText("1 selected")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Mark read (1)" }));

  await waitFor(() => expect(vi.mocked(markNotificationRead)).toHaveBeenCalledWith("t", "n-1"));
});

test("has no detectable accessibility violations", async () => {
  const { container } = renderWithQuery(<Notifications token="t" />);
  await waitFor(() => expect(screen.queryAllByLabelText(/loading/i)).toHaveLength(0));
  await expectNoA11yViolations(container);
});
