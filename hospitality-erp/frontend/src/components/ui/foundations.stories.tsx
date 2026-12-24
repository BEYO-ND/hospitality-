import type { Meta, StoryObj } from "@storybook/react";
import { CalendarDays, Star } from "lucide-react";
import { ICON } from "../../lib/icons";
import { Badge, StatusBadge } from "./badge";
import { Button } from "./button";
import { Checkbox } from "./checkbox";
import { Input } from "./input";
import { Select } from "./select";
import { Skeleton } from "./skeleton";
import { StatCard } from "./stat-card";
import { Textarea } from "./textarea";

const meta = {
  title: "Foundations/Overview",
  parameters: { layout: "padded" },
} satisfies Meta;

export default meta;

type Story = StoryObj;

/* ------------------------------- Colors ------------------------------- */

const palette = [
  { name: "Brand", hex: "#EA580C", className: "bg-brand" },
  { name: "Brand strong", hex: "#C2410C", className: "bg-brand-strong" },
  { name: "Brand soft", hex: "#FFEDD5", className: "bg-brand-soft" },
  { name: "Accent", hex: "#FACC15", className: "bg-accent" },
  { name: "Accent soft", hex: "#FEFCE8", className: "bg-accent-soft" },
  { name: "Danger", hex: "#B91C1C", className: "bg-danger" },
  { name: "Black", hex: "#111111", className: "bg-ink" },
  { name: "Muted", hex: "#525252", className: "bg-muted" },
  { name: "Line", hex: "#E5E5E5", className: "bg-line" },
  { name: "Canvas", hex: "#FAFAFA", className: "bg-canvas" },
  { name: "Surface", hex: "#FFFFFF", className: "bg-surface" },
  { name: "Deep", hex: "#111111", className: "bg-deep" },
];

const chartSeries = [
  { name: "chart.1", className: "bg-chart-1" },
  { name: "chart.2", className: "bg-chart-2" },
  { name: "chart.3", className: "bg-chart-3" },
  { name: "chart.4", className: "bg-chart-4" },
  { name: "chart.5", className: "bg-chart-5" },
];

function Swatch({ name, hex, className }: { name: string; hex?: string; className: string }) {
  return (
    <div className="overflow-hidden rounded-card border border-line bg-surface">
      <div className={`h-16 ${className}`} />
      <div className="px-3 py-2">
        <p className="text-sm font-medium text-ink">{name}</p>
        {hex && <p className="font-mono text-xs text-muted">{hex}</p>}
      </div>
    </div>
  );
}

export const Colors: Story = {
  render: () => (
    <div className="grid gap-6">
      <div>
        <h2 className="type-heading mb-3">Identity palette</h2>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          {palette.map((color) => (
            <Swatch key={color.name} {...color} />
          ))}
        </div>
      </div>
      <div>
        <h2 className="type-heading mb-3">Chart series (fixed order)</h2>
        <div className="flex overflow-hidden rounded-card border border-line">
          {chartSeries.map((series) => (
            <div key={series.name} className="flex-1">
              <div className={`h-10 ${series.className}`} />
              <p className="px-2 py-1 text-center text-xs text-muted">{series.name}</p>
            </div>
          ))}
        </div>
      </div>
      <div>
        <h2 className="type-heading mb-3">Status</h2>
        <div className="flex flex-wrap items-center gap-2">
          <StatusBadge status="confirmed" />
          <StatusBadge status="checked_in" />
          <StatusBadge status="tentative" />
          <StatusBadge status="cancelled" />
          <StatusBadge status="checked_out" />
        </div>
      </div>
    </div>
  ),
};

/* ----------------------------- Type scale ----------------------------- */

export const TypeScale: Story = {
  render: () => (
    <div className="grid max-w-2xl gap-6 bg-surface p-6">
      <div>
        <p className="type-caption mb-1">type-display</p>
        <p className="type-display text-ink">Every stay, effortless.</p>
      </div>
      <div>
        <p className="type-caption mb-1">type-title</p>
        <p className="type-title text-ink">Reservations</p>
      </div>
      <div>
        <p className="type-caption mb-1">type-heading</p>
        <p className="type-heading text-ink">New reservation</p>
      </div>
      <div>
        <p className="type-caption mb-1">type-body</p>
        <p className="type-body text-ink">
          One suite for reservations, housekeeping, finance and the people behind them. Inter keeps dense tables
          legible; Fraunces carries the hospitality character at display sizes.
        </p>
      </div>
      <div>
        <p className="type-caption mb-1">type-caption</p>
        <p className="type-caption">FRONT OFFICE · UPDATED 2 MIN AGO</p>
      </div>
    </div>
  ),
};

/* ------------------------------ Elevation ----------------------------- */

export const Elevation: Story = {
  render: () => (
    <div className="grid gap-4 sm:grid-cols-3">
      {[
        { name: "shadow-card", hint: "Resting surfaces", className: "shadow-card" },
        { name: "shadow-lift", hint: "Hover state", className: "shadow-lift" },
        { name: "shadow-overlay", hint: "Modals, drawers, toasts", className: "shadow-overlay" },
      ].map((elevation) => (
        <div
          key={elevation.name}
          className={`grid h-32 place-items-center rounded-card border border-line bg-surface ${elevation.className}`}
        >
          <div className="text-center">
            <p className="font-mono text-xs text-ink">{elevation.name}</p>
            <p className="text-xs text-muted">{elevation.hint}</p>
          </div>
        </div>
      ))}
    </div>
  ),
};

/* -------------------------------- Radii ------------------------------- */

export const Radii: Story = {
  render: () => (
    <div className="flex flex-wrap items-end gap-4">
      {[
        { name: "rounded-control", className: "rounded-control h-16 w-28" },
        { name: "rounded-card", className: "rounded-card h-16 w-28" },
        { name: "rounded-full", className: "rounded-full h-16 w-28" },
      ].map((radius) => (
        <div key={radius.name} className="grid gap-1">
          <div className={`grid place-items-center border border-line bg-brand-soft ${radius.className}`} />
          <p className="font-mono text-xs text-muted">{radius.name}</p>
        </div>
      ))}
    </div>
  ),
};

/* -------------------------------- Icons ------------------------------- */

export const Icons: Story = {
  render: () => (
    <div className="flex items-end gap-6">
      {Object.entries(ICON).map(([name, size]) => (
        <div key={name} className="grid justify-items-center gap-1">
          <CalendarDays size={size} className="text-brand-strong" aria-hidden="true" />
          <p className="font-mono text-xs text-muted">
            {name} · {size}
          </p>
        </div>
      ))}
    </div>
  ),
};

/* ------------------------------- Controls ----------------------------- */

export const Controls: Story = {
  render: () => (
    <div className="grid max-w-2xl gap-6 bg-surface p-6">
      <div className="flex flex-wrap items-center gap-2">
        <Button>Primary</Button>
        <Button variant="accent">Secondary</Button>
        <Button variant="danger">Destructive</Button>
        <Button variant="secondary">Neutral</Button>
        <Button variant="ghost">Ghost</Button>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Badge>Default</Badge>
        <Badge variant="success">Success</Badge>
        <Badge variant="warning">Warning</Badge>
        <Badge variant="danger">Error</Badge>
        <Badge variant="muted">Muted</Badge>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <Input placeholder="Input" aria-label="Input example" />
        <Select aria-label="Select example">
          <option>Select</option>
        </Select>
        <Textarea placeholder="Textarea" aria-label="Textarea example" rows={2} />
        <label className="flex items-center gap-2 text-sm text-ink">
          <Checkbox defaultChecked /> Checkbox
        </label>
      </div>
      <div className="flex items-center gap-2">
        <Skeleton className="h-9 w-40" />
        <Star size={ICON.md} className="text-accent" aria-hidden="true" />
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        <StatCard label="Rooms occupied" value="179" hint="This week" />
        <StatCard label="Revenue" value="€19,420.50" hint="All lines" tone="accent" />
        <StatCard label="Overdue bills" value="3" hint="Needs attention" tone="danger" />
      </div>
    </div>
  ),
};
