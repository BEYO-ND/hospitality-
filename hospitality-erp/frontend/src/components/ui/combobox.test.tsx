import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { Combobox, type ComboboxOption } from "./combobox";

const options: ComboboxOption[] = [
  { value: "p1", label: "P1 - Harbour Hotel" },
  { value: "p2", label: "P2 - Mountain Villa" },
  { value: "p3", label: "P3 - City Suites" },
];

function Harness({ onChange }: { onChange?: (value: string) => void }) {
  const [value, setValue] = useState("");
  return (
    <Combobox
      id="property"
      options={options}
      value={value}
      onChange={(next) => {
        setValue(next);
        onChange?.(next);
      }}
    />
  );
}

test("filters options and selects with the mouse", () => {
  const onChange = vi.fn();
  render(<Harness onChange={onChange} />);
  const input = screen.getByRole("combobox");
  fireEvent.focus(input);
  expect(screen.getAllByRole("option")).toHaveLength(3);

  fireEvent.change(input, { target: { value: "villa" } });
  expect(screen.getAllByRole("option")).toHaveLength(1);
  fireEvent.mouseDown(screen.getByRole("option", { name: /mountain/i }));
  expect(onChange).toHaveBeenCalledWith("p2");
  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
});

test("selects with the keyboard and closes on Escape", () => {
  const onChange = vi.fn();
  render(<Harness onChange={onChange} />);
  const input = screen.getByRole("combobox");
  fireEvent.focus(input);
  fireEvent.keyDown(input, { key: "ArrowDown" });
  fireEvent.keyDown(input, { key: "Enter" });
  expect(onChange).toHaveBeenCalledWith("p2");

  fireEvent.focus(input);
  fireEvent.keyDown(input, { key: "Escape" });
  expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
});

test("supports remote search with loading, error and empty states", () => {
  const onSearch = vi.fn();
  const { rerender } = render(<Combobox options={[]} value="" onChange={() => {}} onSearch={onSearch} />);
  const input = screen.getByRole("combobox");
  fireEvent.focus(input);
  fireEvent.change(input, { target: { value: "har" } });
  expect(onSearch).toHaveBeenCalledWith("har");
  expect(screen.getByText("No matches")).toBeInTheDocument();

  rerender(<Combobox options={[]} value="" onChange={() => {}} onSearch={onSearch} loading />);
  expect(screen.getByText(/searching/i)).toBeInTheDocument();

  rerender(<Combobox options={[]} value="" onChange={() => {}} onSearch={onSearch} error="Search failed" />);
  expect(screen.getByRole("alert")).toHaveTextContent("Search failed");

  // Remote mode shows the options as given; the caller owns filtering.
  rerender(<Combobox options={[{ value: "p1", label: "Harbour" }]} value="" onChange={() => {}} onSearch={onSearch} />);
  expect(screen.getByRole("option", { name: "Harbour" })).toBeInTheDocument();
});
