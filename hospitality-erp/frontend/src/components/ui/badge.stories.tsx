import type { Meta, StoryObj } from "@storybook/react";
import { Badge, StatusBadge } from "./badge";

const meta: Meta<typeof Badge> = {
  title: "UI/Badge",
  component: Badge,
  args: { children: "Badge" },
};

export default meta;

type Story = StoryObj<typeof Badge>;

export const Default: Story = {};
export const Success: Story = { args: { variant: "success", children: "confirmed" } };
export const Warning: Story = { args: { variant: "warning", children: "tentative" } };
export const Danger: Story = { args: { variant: "danger", children: "cancelled" } };

export const ReservationStatuses: Story = {
  render: () => (
    <div className="flex flex-wrap gap-2">
      {["tentative", "confirmed", "checked_in", "checked_out", "cancelled", "no_show"].map((status) => (
        <StatusBadge key={status} status={status} />
      ))}
    </div>
  ),
};
