import type { Meta, StoryObj } from "@storybook/react";
import { EmptyState } from "../feedback/empty-state";
import { ErrorState } from "../feedback/error-state";
import { Input } from "./input";

const meta: Meta<typeof Input> = {
  title: "UI/Input",
  component: Input,
  args: { placeholder: "Type here..." },
};

export default meta;

type Story = StoryObj<typeof Input>;

export const Default: Story = {};
export const Disabled: Story = { args: { disabled: true } };

export const FeedbackStates: Story = {
  render: () => (
    <div className="grid max-w-md gap-4">
      <Input placeholder="With a value" defaultValue="Deluxe Room" />
      <EmptyState title="No reservations yet" description="Create the first reservation." />
      <ErrorState message="409: Unit is blocked for these dates" onRetry={() => {}} />
    </div>
  ),
};
