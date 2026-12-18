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
