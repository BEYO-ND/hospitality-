import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";
import { markNotificationRead } from "../../api";
import { NotificationInbox } from "./notification-inbox";

vi.mock("../../api", () => ({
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
  markNotificationRead: vi.fn().mockResolvedValue({ id: "n-1", read_at: "2026-12-20T11:00:00Z" }),
}));

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test("shows the unread badge, marks all read and opens the inbox", async () => {
  const onViewAll = vi.fn();
  renderWithQuery(<NotificationInbox token="t" onViewAll={onViewAll} />);
  const trigger = await screen.findByRole("button", { name: /notifications, 1 unread/i });
  fireEvent.click(trigger);
  expect(await screen.findByText("guest@example.com")).toBeInTheDocument();
  expect(screen.getByText("guest@example.com")).toHaveClass("font-semibold");
  expect(screen.getByText("guest@example.com").closest("li")).toHaveClass("bg-brand-soft/35");
  fireEvent.click(screen.getByRole("button", { name: /mark all read/i }));
  await waitFor(() => expect(vi.mocked(markNotificationRead)).toHaveBeenCalledWith("t", "n-1"));
  fireEvent.click(screen.getByRole("button", { name: /view all notifications/i }));
  expect(onViewAll).toHaveBeenCalledTimes(1);
});
